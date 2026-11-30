"""Independent S3 model, derived from specification before candidate inspection.

Only reviewer support/selection modules are imported. No submission code or key.json.
"""
from copy import deepcopy
from datetime import date
import json
import re

import support_oracle as support
from selection_oracle import FIELDS as SIX, browser_sentences, metadata, select, timestamp, header_line

TITLES = ('cfo', 'coo', 'cto')
FIELDS = [*SIX, 'executives']
PHRASES = {'cfo': ('chief financial officer', 'CFO'),
           'coo': ('chief operating officer', 'COO'),
           'cto': ('chief technology officer', 'CTO')}


def identity(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def valid_date(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return None


def effective(text, published):
    lines = text.splitlines()
    if lines and header_line(lines[0]):
        for line in lines:
            if not line.strip():
                break
            if line.startswith('Effective:'):
                parsed = valid_date(line.split(':', 1)[1].strip())
                if parsed:
                    return parsed
    instant = timestamp(published)
    return instant.date().isoformat() if instant else None


def executive_support(domain, title, excerpt):
    text = support.collapse(excerpt)
    company = domain.split('.')[0].replace('-', ' ')
    if len(support.sentences(text)) != 1:
        return None
    if not any(support.whole(n).search(text) for n in (company, domain)):
        return None
    if not any(support.whole(p).search(text) for p in PHRASES[title]):
        return None
    if any(support.whole(p).search(text) for p in support.NEGATIONS):
        return None
    reduced = support.whole(company).sub('|', text)
    for phrase in PHRASES[title]:
        reduced = support.whole(phrase).sub('|', reduced)
    names = [reduced[r[0].start():r[-1].end()] for r in support.runs(reduced) if 2 <= len(r) <= 3]
    return names[0] if names and len(set(names)) == 1 else None


def page_version(domain, url, text, provider='nimble', header_text=None):
    source = text if header_text is None else header_text
    kind, published = metadata(domain, url, source)
    start = effective(source, published)
    candidates, seen = [], set()
    for excerpt in browser_sentences(text):
        for field in (*SIX, *TITLES):
            value = executive_support(domain, field, excerpt) if field in TITLES else support.supported(domain, field, excerpt)
            key = (field, identity(value))
            if value is None or key in seen:
                continue
            seen.add(key)
            item = dict(field='executives' if field in TITLES else field,
                        value=value, url=url, excerpt=excerpt, provider=provider,
                        kind=kind, published_at=published, true_from=start)
            if field in TITLES:
                item['title'] = field
            candidates.append(item)
    return {'url': url, 'true_from': start, 'candidates': candidates}


def choose(candidates, field):
    items = [{k: deepcopy(v) for k, v in c.items() if k != 'field'}
             for c in candidates if c['field'] == field]
    if field != 'executives':
        result = select(items)
        result['true_from'] = result['candidates'][0]['true_from'] if items else None
        return result
    groups = [select([c for c in items if c['title'] == title]) for title in TITLES]
    present = [(title, group) for title, group in zip(TITLES, groups) if group['value'] is not None]
    dates = [group['candidates'][0]['true_from'] for _, group in present]
    return dict(value=[{'title': title, 'name': group['value']} for title, group in present] or None,
                status='unknown' if not present else 'contested' if any(g['status'] == 'contested' for g in groups) else 'known',
                true_from=max(dates) if dates and all(d is not None for d in dates) else None,
                citations=[c for _, group in present for c in group['citations']],
                candidates=[c for group in groups for c in group['candidates']])


def classify(field, before, after):
    if identity(before['value']) == identity(after['value']):
        return None
    if field != 'executives':
        dates = (before['true_from'], after['true_from'])
        return 'correction' if before['value'] is not None and after['value'] is not None and all(dates) and dates[1] <= dates[0] else 'change'
    old = {c['title']: c for c in before['candidates'] if c['selected']}
    new = {c['title']: c for c in after['candidates'] if c['selected']}
    differing = [t for t in TITLES if old.get(t, {}).get('value') != new.get(t, {}).get('value')]
    corrected = [t in old and t in new and old[t]['true_from'] is not None and new[t]['true_from'] is not None
                 and new[t]['true_from'] <= old[t]['true_from'] for t in differing]
    return 'correction' if all(corrected) else 'change'


class Timeline:
    """One dossier. Build order is list order, independently of timestamp offsets."""
    def __init__(self, domain):
        self.domain = domain
        self.builds, self.seen, self.feed = [], {}, []
        self.history = {field: [] for field in FIELDS}
        self.current = {field: {**choose([], field), 'learned_at': None} for field in FIELDS}

    def add(self, now, pages, spend=0, outcome='ready'):
        assert timestamp(now) is not None
        record = {'time': now, 'spend': spend, 'outcome': outcome}
        if outcome != 'ready':
            self.builds.append(record)
            return
        first = not any(b['outcome'] == 'ready' for b in self.builds)
        pages = deepcopy(pages)
        flat = []
        for page in pages:
            for c in page['candidates']:
                key = (c['field'], c.get('title'), identity(c['value']), c['url'], c['provider'])
                c['learned_at'] = self.seen.setdefault(key, now)
                c['retrieved_at'] = now
                flat.append(c)
        fields = {}
        for field in FIELDS:
            before, after = self.current[field], choose(flat, field)
            change = classify(field, before, after)
            after['learned_at'] = None if after['value'] is None else now if change else before['learned_at']
            if change:
                kind = 'initial' if first and after['value'] is not None else change
                # D3-6: disappearance history records build time; current unknown stays null.
                entry = {k: deepcopy(after[k]) for k in ('value', 'true_from', 'citations')}
                entry.update(type=kind, learned_at=now)
                self.history[field].append(entry)
                if kind != 'initial':
                    self.feed.append(dict(seq=len(self.feed)+1, domain=self.domain, field=field,
                                          type=kind, **{'from': deepcopy(before['value']), 'to': deepcopy(after['value'])},
                                          true_from=after['true_from'], learned_at=now))
            fields[field] = after
        self.current = fields
        record.update(pages=pages, fields=deepcopy(fields))
        self.builds.append(record)

    def snapshot(self, as_of):
        admitted = [b for b in self.builds if timestamp(b['time']) <= timestamp(as_of)]
        ready = [b for b in admitted if b['outcome'] == 'ready']
        if not ready:
            return None
        last = ready[-1]
        return {'fields': deepcopy(last['fields']), 'researched_at': last['time'],
                'state': 'ready', 'spent_units': sum(b['spend'] for b in admitted)}

    def values(self, true_at, as_of):
        assert valid_date(true_at)
        if self.snapshot(as_of) is None:
            return None
        by_url = {}
        for build in self.builds:
            if build['outcome'] != 'ready' or timestamp(build['time']) > timestamp(as_of):
                continue
            for version in build['pages']:
                previous = by_url.setdefault(version['url'], [])
                start = version['true_from']
                if start is None:
                    previous.clear()
                else:
                    previous[:] = [v for v in previous if v['true_from'] is None or v['true_from'] < start]
                previous.append(version)
        flat = []
        for versions in by_url.values():
            holding = [v for v in versions if v['true_from'] is not None and v['true_from'] <= true_at]
            if holding:
                flat.extend(max(holding, key=lambda v: v['true_from'])['candidates'])
        return {field: {k: v for k, v in choose(flat, field).items() if k in ('value', 'true_from', 'citations')}
                for field in FIELDS}
