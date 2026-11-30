"""Freeze expected sample/crafted outcomes without reading a submission."""
from pathlib import Path
import hashlib
import json
from temporal_oracle import FIELDS, Timeline, page_version, choose

ROOT = Path(__file__).resolve().parent
SAMPLE = Path('/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample')


def served(page):
    headers = [(name, page.get(key)) for name, key in
               [('Kind', 'kind'), ('Published', 'published_at'), ('Effective', 'true_from')]]
    return ''.join(f'{k}: {v}\n' for k, v in headers if v is not None) + '\n' + page['text']


def pages_at(company, epoch):
    research = {c['url'] for provider in company.get('research', {}).values()
                for c in provider.get(str(epoch), [])}
    return [page_version(company['domain'], p['url'], served(p)) for p in company['pages']
            if epoch in p['epochs'] and (p.get('searchable', True) or p['url'] in research)]


def dump(name, value):
    (ROOT/name).write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n')


def sample():
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(SAMPLE.glob('*.test.json'))}
    assert len(hashes) == 12, (SAMPLE, len(hashes))
    for epoch in (0, 1):
        output = {}
        for file in sorted(SAMPLE.glob('*.test.json')):
            company = json.loads(file.read_text())
            pages = pages_at(company, epoch)
            flat = [c for p in pages for c in p['candidates']]
            output[company['domain']] = {'pages': pages, 'fields': {f: choose(flat, f) for f in FIELDS}}
        fields = [f for c in output.values() for f in c['fields'].values()]
        summary = {'companies': len(output), 'candidates': sum(len(f['candidates']) for f in fields),
                   'selected_fields': sum(f['value'] is not None for f in fields),
                   'contested_fields': sum(f['status'] == 'contested' for f in fields),
                   'executive_members': sum(len(c['fields']['executives']['value'] or []) for c in output.values())}
        dump(f'expected-epoch{epoch}.json', {'epoch': epoch, 'corpus_sha256': hashes, 'summary': summary, 'companies': output})
        print('sample', epoch, summary)


def fixture():
    domain = 'timeline-lab.test'
    url = f'https://{domain}/facts'
    def page(epoch, text, start, published='2026-01-01T00:00:00Z', target=url):
        return dict(url=target, title='Timeline Lab company facts', text=text, true_from=start,
                    published_at=published, kind='own', epochs=[epoch], searchable=True, facts={},
                    lineage={'registrant': domain, 'canonical': None, 'first_published_by': None})
    base = 'Timeline Lab registered as Timeline Lab, Inc.\nTimeline Lab headquartered in Oslo.\nTimeline Lab founded in 2014.\nTimeline Lab employs 120 people.\nTimeline Lab raised $12M.\n'
    pages = [
        page(0, base+'Timeline Lab CEO: Dana Ruiz.\nTimeline Lab CFO: Ana Silva.\nTimeline Lab CTO: Ben Okafor.', '2025-01-01'),
        page(1, base.replace('Oslo','Paris').replace('2014','2015').replace('120','300').replace('$12M','$20M')+'Timeline Lab CEO: Lee Park.\nTimeline Lab CFO: Eva Stone.\nTimeline Lab COO: Mia Chen.\nTimeline Lab CTO: Ben Okafor.', '2025-03-01'),
        page(2, base+'Timeline Lab CEO: Sam Ortiz.\nTimeline Lab CFO: Ana Silva.\nTimeline Lab COO: Mia Chen.\nTimeline Lab CTO: Ben Okafor.', '2025-02-01'),
        page(3, 'Company information is unavailable.', '2025-04-01'),
        page(4, 'Timeline Lab CEO: Dana Ruiz.\nTimeline Lab CFO: Ana Silva.', None, None),
        page(5, 'Timeline Lab CEO: Lee Park.\nTimeline Lab CFO: Eva Stone.', '2025-01-15'),
        page(6, 'Timeline Lab CEO: Lee Park.\nTimeline Lab CFO: Eva Stone.', '2024-12-01'),
        # Earlier page absent at epoch7: it is NOT a gathered empty version.
        page(7, 'Timeline Lab COO: Mia Chen.', '2025-05-01', target=f'https://{domain}/other'),
    ]
    company = {'domain': domain, 'names': ['Timeline Lab'], 'pages': pages, 'research': {'nimble': {}}}
    directory = ROOT/'temporal-corpus'
    directory.mkdir(exist_ok=True)
    (directory/(domain+'.json')).write_text(json.dumps(company, indent=2)+'\n')
    (directory/'traits.json').write_text(json.dumps({'seed': 47, 'providers': {'nimble': {'noise': 0, 'rate_limit': 0}}})+'\n')
    model = Timeline(domain)
    sequence = []
    for epoch in range(8):
        # Epoch1/2 share the same instant with different offset spellings.
        now = '2026-03-02T12:00:00+03:00' if epoch == 2 else f'2026-03-{max(epoch,1)+1:02d}T09:00:00Z'
        if epoch == 0:
            now = '2026-03-01T09:00:00Z'
        model.add(now, pages_at(company, epoch))
        dates = ['2024-11-30','2024-12-01','2025-01-01','2025-01-14','2025-01-15','2025-02-01','2025-03-01','2025-04-01','2025-05-01']
        sequence.append({'epoch': epoch, 'time': now, 'fields': model.current,
                         'history': json.loads(json.dumps(model.history)), 'feed': json.loads(json.dumps(model.feed)),
                         'values': {d: model.values(d, now) for d in dates}})
    dump('expected-temporal.json', {'domain': domain, 'sequence': sequence,
                                   'corpus_sha256': hashlib.sha256((directory/(domain+'.json')).read_bytes()).hexdigest()})
    print('temporal', len(sequence), 'builds', len(model.feed), 'feed entries')


if __name__ == '__main__':
    sample()
    fixture()
