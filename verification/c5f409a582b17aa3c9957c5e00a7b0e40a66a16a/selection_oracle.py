"""Independent S2 oracle: browser prose -> candidates -> deterministic selection.

No submission imports or supplied support labels. Stage1 Appendix-A oracle reused.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from support_oracle import PHRASES, capitalized, collapse, prose, sentences, supported

FIELDS = list(PHRASES)
AUTHORITY = {'own': 0, 'filing': 0, 'news': 1, 'aggregator': 2, None: 2}
PROVIDERS = {'nimble': 0, 'tavily': 1, 'kernel': 2, 'browserbase': 3}
STAMP = re.compile(r'^\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})$')


def timestamp(value):
    if not isinstance(value, str) or not STAMP.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value.replace('z', '+00:00').replace('Z', '+00:00')).astimezone(timezone.utc)
    except ValueError:
        return None


def normalize(domain):
    value = domain.strip().lower().removesuffix('.')
    return value[4:] if value.startswith('www.') else value


def header_line(line):
    if ': ' not in line:
        return False
    return all(capitalized(w) for w in line.split(': ', 1)[0].split('-'))


def metadata(domain, url, text):
    lines = text.splitlines()
    headers = {}
    if lines and header_line(lines[0]):
        for line in lines:
            if not line:
                break
            if ': ' in line:
                name, value = line.split(': ', 1)
                headers.setdefault(name, value)
    kind = headers.get('Kind')
    if kind not in ('own', 'filing', 'news', 'aggregator'):
        kind = 'own' if normalize(urlsplit(url).hostname or '') == domain else 'aggregator'
    published = headers.get('Published')
    return kind, published if timestamp(published) is not None else None


def browser_sentences(text):
    """D2-10: rendered browser text is whole; A.1 and 1..500 apply, no cut heuristic."""
    return [collapse(sentence) for sentence in sentences(prose(text))
            if 1 <= len(collapse(sentence)) <= 500]


def value_key(value):
    return ('int', value) if type(value) is int else ('str', value.strip())


def rank(candidate):
    published = timestamp(candidate.get('published_at'))
    # Datetime differences avoid a platform-local time zone or lexicographic offset error.
    seconds = (published-datetime(1970, 1, 1, tzinfo=timezone.utc)).total_seconds() if published else 0
    return (AUTHORITY[candidate.get('kind')], published is None, -seconds,
            candidate['url'], PROVIDERS[candidate['provider']], value_key(candidate['value']))


def select(candidates):
    ranked = sorted(deepcopy(candidates), key=rank)
    for index, candidate in enumerate(ranked):
        if isinstance(candidate['value'], str):
            candidate['value'] = candidate['value'].strip()
        candidate['selected'] = index == 0
    if not ranked:
        return {'value': None, 'status': 'unknown', 'citations': [], 'candidates': []}
    value = ranked[0]['value']
    distinct = {value_key(c['value']) for c in ranked}
    citations = [{k: c[k] for k in ('url', 'excerpt', 'provider')}
                 for c in ranked if value_key(c['value']) == value_key(value)]
    return {'value': value, 'status': 'known' if len(distinct) == 1 else 'contested',
            'citations': citations, 'candidates': ranked}


def page_candidates(domain, url, text, provider='nimble', retrieved_at=None, header_text=None):
    kind, published = metadata(domain, url, text if header_text is None else header_text)
    result = {field: [] for field in FIELDS}
    seen = set()
    for excerpt in browser_sentences(text):
        for field in FIELDS:
            value = supported(domain, field, excerpt)
            key = (field, value_key(value)) if value is not None else None
            if value is None or key in seen:
                continue
            seen.add(key)
            result[field].append({'value': value, 'url': url, 'excerpt': excerpt,
                                  'provider': provider, 'kind': kind,
                                  'published_at': published, 'retrieved_at': retrieved_at})
    return result


def corpus_expected(corpus, epoch=0):
    """Browser initial prose is entry.text; static_text is intentionally not used."""
    results, hashes = {}, {}
    for file in sorted(Path(corpus).glob('*.test.json')):
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        company = json.loads(file.read_text())
        domain = company['domain']
        research_urls = {r['url'] for provider in company.get('research', {}).values()
                         for r in provider.get(str(epoch), [])}
        all_candidates = {field: [] for field in FIELDS}
        for page in company['pages']:
            if epoch not in page['epochs'] or (not page.get('searchable', True) and page['url'] not in research_urls):
                continue
            assert not page.get('disclosures'), 'Preparation assumes shipped no-disclosure corpus contract'
            headers = ''.join(f'{k}: {v}\n' for k, v in [('Kind', page.get('kind')), ('Published', page.get('published_at'))] if v is not None)
            text = headers+'\n'+page['text'] if headers else page['text']
            fields = page_candidates(domain, page['url'], text, retrieved_at='2026-03-01T09:00:00+00:00')
            for field in FIELDS:
                all_candidates[field].extend(fields[field])
        results[domain] = {field: select(all_candidates[field]) for field in FIELDS}
    return {'epoch': epoch, 'corpus_sha256': hashes, 'companies': results}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('corpus'); parser.add_argument('output'); parser.add_argument('--epoch', type=int, default=0)
    args = parser.parse_args()
    result = corpus_expected(args.corpus, args.epoch)
    Path(args.output).write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n')
    fields = [f for company in result['companies'].values() for f in company.values()]
    print(json.dumps({'companies': len(result['companies']), 'fields': len(fields),
                      'known_or_contested': sum(f['value'] is not None for f in fields),
                      'contested': sum(f['status'] == 'contested' for f in fields),
                      'candidates': sum(len(f['candidates']) for f in fields)}))
