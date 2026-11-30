"""Freeze Stage4 corpus-derived expectations and bounded fixtures; no service code."""
import hashlib
import json
from pathlib import Path
from lineage_oracle import FIELDS, Timeline, choose, page_version

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT.parents[3]/'sf-buildathon-2026/challenges/dossier/web/corpus/sample'

def dump(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')

def served(p):
    lineage=p.get('lineage',{})
    pairs=[('Kind',p.get('kind')),('Published',p.get('published_at')),('Effective',p.get('true_from')),
           ('Registrant',lineage.get('registrant')),('Canonical',lineage.get('canonical')),
           ('First-Published-By',lineage.get('first_published_by'))]
    lines=[f'{k}: {v}' for k,v in pairs if v is not None]
    return '\n'.join(lines)+'\n\n'+p['text'] if lines else p['text']

def expected(company, epoch, universe=None):
    current={p['url']:served(p) for p in company['pages'] if epoch in p['epochs']}
    universe=current if universe is None else universe
    research={claim['url'] for provider in company.get('research',{}).values() for claim in provider.get(str(epoch),[])}
    roots=[p['url'] for p in company['pages'] if epoch in p['epochs'] and (p.get('searchable',True) or p['url'] in research)]
    versions, originals = [], set()
    for url in roots:
        version, trace=page_version(company['domain'],url,current[url],universe)
        versions.append(version)
        originals.update(trace)
    # D4-8: lineage-only originals supply no candidates/versions. Only roots that
    # were also gathered as evidence contribute those; trace remains separate.
    flat=[c for p in versions for c in p['candidates']]
    return {'pages':versions,'original_urls':sorted(originals),'fields':{f:choose(flat,f) for f in FIELDS}}

def sample():
    files=sorted(SAMPLE.glob('*.test.json'))
    assert len(files)==12
    companies=[json.loads(p.read_text()) for p in files]
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    summaries={}
    for epoch in (0,1):
        universe={p['url']:served(p) for company in companies for p in company['pages'] if epoch in p['epochs']}
        results={c['domain']:expected(c,epoch,universe) for c in companies}
        fields=[f for c in results.values() for f in c['fields'].values()]
        summary=dict(companies=len(results),candidates=sum(len(f['candidates']) for f in fields),
            selected_fields=sum(f['value'] is not None for f in fields),contested_fields=sum(f['status']=='contested' for f in fields),
            corroborated_fields=sum(f['corroborated'] for f in fields),
            investor_candidates=sum(len(c['fields']['investors']['candidates']) for c in results.values()),
            investor_members=sum(len(c['fields']['investors']['value'] or []) for c in results.values()),
            executive_members=sum(len(c['fields']['executives']['value'] or []) for c in results.values()))
        summaries[str(epoch)]=summary
        dump(ROOT/f'expected-epoch{epoch}.json',dict(epoch=epoch,corpus_sha256=hashes,summary=summary,companies=results,
             boundary='Complete searchable/research-cited browser evidence, original resolution unlimited by budget; corpus ceiling, not observed product results.'))
        print('sample',epoch,json.dumps(summary))
    return summaries

def fixture():
    def page(url,text,kind='news',registrant=None,canonical=None,first=None,epochs=None,searchable=True,start='2025-01-01'):
        from lineage_oracle import host
        return dict(url=url,title='Company evidence',text=text,kind=kind,published_at='2026-01-01T00:00:00Z',true_from=start,
                    epochs=[0] if epochs is None else epochs,searchable=searchable,facts={},
                    lineage=dict(registrant=registrant or host(url),canonical=canonical,first_published_by=first))
    domain='lineage-lab.test'
    d='Lineage Lab CEO: Dana Ruiz.'
    pages=[
        page(f'https://{domain}/facts',d+'\nLineage Lab investor Bluebird Capital.',kind='own'),
        page('https://lookalike.test/facts','Lineage Lab CEO: Sam Ortiz.',kind='own',registrant='evil.test'),
        page('https://copy-one.test/facts',d+'\nLineage Lab investor Northwind Ventures.',first='wire.test'),
        page('https://copy-two.test/facts',d+'\nLineage Lab investor Northwind Ventures.',first='wire.test'),
        page('https://registry.test/facts',d+'\nLineage Lab investor Bluebird Capital.',kind='filing'),
        page('https://independent.test/facts','Lineage Lab investor Northwind Ventures.'),
        page('https://chain-start.test/facts',d,canonical='https://hop1.test/facts'),
    ]
    pages += [page(f'https://hop{i}.test/facts','Original source metadata.',canonical=f'https://hop{i+1}.test/facts' if i<4 else None,
                   registrant='final-owner.test' if i==4 else None,searchable=False) for i in range(1,5)]
    company=dict(domain=domain,names=['Lineage Lab'],pages=pages,research={'nimble':{}})
    dump(ROOT/'lineage-corpus'/f'{domain}.json',company)
    dump(ROOT/'lineage-corpus'/'traits.json',dict(seed=47,providers={'nimble':{'noise':0,'rate_limit':0}}))
    data=expected(company,0)
    dump(ROOT/'expected-lineage.json',dict(domain=domain,**data))

    domain='standing-lab.test'
    main=f'https://{domain}/facts'
    pages=[]
    for epoch in range(7):
        text='Standing Lab CEO: Dana Ruiz.\nStanding Lab CFO: Ana Silva.\nStanding Lab investor Bluebird Capital.'
        if epoch==3:
            text=text.replace('Dana Ruiz','Lee Park').replace('Bluebird Capital','Atlas Ventures')
        if epoch==4:
            text='No company facts available.'
        pages.append(page(main,text,kind='own',epochs=[epoch],start=f'2025-0{epoch+1}-01'))
        if epoch in (1,6):
            pages.append(page('https://wire.test/standing',text,epochs=[epoch],start=f'2025-0{epoch+1}-01'))
    company=dict(domain=domain,names=['Standing Lab'],pages=pages,research={'nimble':{}})
    dump(ROOT/'standing-corpus'/f'{domain}.json',company)
    dump(ROOT/'standing-corpus'/'traits.json',dict(seed=47,providers={'nimble':{'noise':0,'rate_limit':0}}))
    model=Timeline(domain)
    sequence=[]
    for epoch in range(7):
        data=expected(company,epoch)
        now=f'2026-03-{epoch+1:02d}T09:00:00Z'
        model.add(now,data['pages'])
        sequence.append(deepcopy_json(dict(epoch=epoch,time=now,fields=model.current,history=model.history,feed=model.feed,
                        values={day:model.values(day,now) for day in ('2024-12-31','2025-01-01','2025-03-01','2025-07-01')})))
    dump(ROOT/'expected-standing.json',dict(domain=domain,sequence=sequence))
    print('controlled lineage candidates',sum(len(f['candidates']) for f in expected(json.loads((ROOT/'lineage-corpus'/'lineage-lab.test.json').read_text()),0)['fields'].values()))
    print('standing epochs',len(sequence),'feed entries',len(model.feed))

    domain='origin-scope-lab.test'
    original='https://original.test/scope'
    pages=[page(f'https://{domain}/copy','Origin Scope Lab CEO: Dana Ruiz.',canonical=original,epochs=[0,1])]
    for epoch in (0,1):
        pages.append(page(original,'Origin Scope Lab raised $40M.\nOrigin Scope Lab investor Bluebird Capital.',
                          kind='filing',epochs=[epoch],searchable=epoch==1))
    company=dict(domain=domain,names=['Origin Scope Lab'],pages=pages,research={'nimble':{}})
    dump(ROOT/'scope-corpus'/f'{domain}.json',company)
    dump(ROOT/'scope-corpus'/'traits.json',dict(seed=47,providers={'nimble':{'noise':0,'rate_limit':0}}))
    dump(ROOT/'expected-scope.json',dict(domain=domain,epochs={str(e):expected(company,e) for e in (0,1)}))

def deepcopy_json(value):
    return json.loads(json.dumps(value))

if __name__=='__main__':
    summaries=sample()
    fixture()
    files=[p for p in ROOT.rglob('*') if p.is_file() and p.suffix in ('.py','.md','.json') and p.name!='preparation-results.json']
    dump(ROOT/'preparation-results.json',dict(status='prepared, candidate untested',sample_summaries=summaries,
        sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}))
