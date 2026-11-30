"""Independent Stage4 model. Only verifier modules, no submission imports.

Full-corpus lineage resolution assumes originals available; an allow callback models
budget refusal. Execution must also compare the actual served/fetched page set.
"""
from copy import deepcopy
import re
import ipaddress
from urllib.parse import urlsplit
import support_oracle as support
import temporal_oracle as temporal
from selection_oracle import metadata, rank, normalize, header_line, browser_sentences

FIELDS = [*temporal.FIELDS, 'investors']
PHRASES = ('investor', 'investors', 'led by', 'backed by', 'participated')
SUFFIXES = {'Ventures', 'Capital', 'Partners', 'Fund', 'Investments', 'Holdings', 'Equity'}


def domain(value):
    if not isinstance(value, str):
        return None
    value = normalize(value)
    labels = value.split('.')
    return value if len(value) <= 253 and len(labels) >= 2 and all(
        re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', p) for p in labels) else None


def host(url):
    # D4-13: independent host model; no product imports. Preserve IPv6 spelling.
    try:
        value = (urlsplit(url).hostname or '').lower().rstrip('.')
    except (ValueError, TypeError):
        return None
    if value.startswith('www.'):
        value = value[4:]
    if not value or any(c.isspace() for c in value):
        return None
    if ':' in value:
        if '%' in value:
            return None
        try:
            ipaddress.IPv6Address(value)
        except ValueError:
            return None
    return value or None


def emittable(value):
    """D4-13 independent roundtrip predicate; upgrade exception is separate."""
    if not isinstance(value, str) or not value:
        return False
    url = 'https://[' + value + ']/' if ':' in value else 'https://www.' + value + '/'
    return host(url) == value


def headers(text):
    lines = text.splitlines()
    out = {}
    if lines and header_line(lines[0]):
        for line in lines:
            if not line.strip():
                break
            if ':' in line:
                key, value = line.split(':', 1)
                out.setdefault(key, value.strip())
    return out


def page_info(company, url, text):
    h = headers(text)
    owner = domain(h.get('Registrant')) or host(url)
    kind, published = metadata(company, url, text)
    if kind == 'own' and owner != company:
        kind = 'aggregator'
    canonical = h.get('Canonical')
    if not canonical or not host(canonical) or urlsplit(canonical).scheme not in ('http', 'https'):
        canonical = None
    return dict(kind=kind, published_at=published, registrant=owner, canonical=canonical,
                first=domain(h.get('First-Published-By')),
                lookalike=h.get('Kind') == 'own' and owner != host(url))


def origin(company, url, pages, allow=None):
    """Return domain and required original-request trace; loops consume hop allowance."""
    trace = []
    def walk(target, hops):
        text = pages.get(target)
        if text is None:
            return host(target)
        info = page_info(company, target, text)
        if info['first']:
            return info['first']
        original = info['canonical']
        if original and original != target:
            if hops == 3:
                return host(original)
            if allow is not None and not allow(original):
                return host(original)
            trace.append(original)
            return walk(original, hops + 1)
        return company if info['lookalike'] else info['registrant']
    return walk(url, 0), trace


def investor_support(company, excerpt):
    text = support.collapse(excerpt)
    name = company.split('.')[0].replace('-', ' ')
    if len(support.sentences(text)) != 1 or not any(support.whole(x).search(text) for x in (company, name)):
        return []
    if not any(support.whole(x).search(text) for x in PHRASES) or any(support.whole(x).search(text) for x in support.NEGATIONS):
        return []
    # Preserve positions so the amount/led-by exception can use original offsets.
    reduced = support.whole(name).sub(lambda m: '|' * len(m.group()), text)
    for phrase in PHRASES:
        reduced = support.whole(phrase).sub(lambda m: '|' * len(m.group()), reduced)
    special_starts = set()
    if support.AMOUNTS.search(text):
        for phrase in ('led by', 'backed by'):
            for m in support.whole(phrase).finditer(text):
                if text[m.end():m.end()+1] == ' ':
                    special_starts.add(m.end()+1)
    names = []
    for run in support.runs(reduced):
        if (len(run) >= 2 and run[-1].group() in SUFFIXES) or run[0].start() in special_starts:
            names.append(text[run[0].start():run[-1].end()])
    return list(dict.fromkeys(names))


def page_version(company, url, text, pages, provider='nimble', allow=None):
    version = temporal.page_version(company, url, text, provider)
    info = page_info(company, url, text)
    source, trace = origin(company, url, pages, allow)
    seen = set()
    for excerpt in browser_sentences(text):
        for name in investor_support(company, excerpt):
            if name in seen:
                continue
            seen.add(name)
            version['candidates'].append(dict(field='investors', value=name, url=url, excerpt=excerpt,
                provider=provider, kind=info['kind'], published_at=info['published_at'], true_from=version['true_from']))
    for candidate in version['candidates']:
        candidate.update(kind=info['kind'], origin=source)
    return version, trace


def member_groups(field, result):
    if result['value'] is None:
        return {}
    if field == 'executives':
        return {(m['title'], m['name']): [c for c in result['candidates'] if c['title'] == m['title'] and c['value'] == m['name']]
                for m in result['value']}
    if field == 'investors':
        return {(name,): [c for c in result['candidates'] if c['value'] == name] for name in result['value']}
    return {(temporal.identity(result['value']),): [c for c in result['candidates'] if c['value'] == result['value']]}


def choose(candidates, field):
    if field != 'investors':
        result = temporal.choose(candidates, field)
    else:
        ranked = sorted([{k: deepcopy(v) for k, v in c.items() if k != 'field'}
                         for c in candidates if c['field'] == field], key=rank)
        groups = {name: [c for c in ranked if c['value'] == name] for name in sorted({c['value'] for c in ranked})}
        members = [name for name, group in groups.items() if any(c['kind'] in ('own', 'filing') for c in group)
                   or len({c['origin'] for c in group}) >= 2]
        dates = [min((c['true_from'] for c in groups[name] if c['true_from'] is not None), default=None) for name in members]
        for c in ranked:
            c['selected'] = c['value'] in members
        result = dict(value=members or None, status='known' if members else 'unknown', candidates=ranked,
                      citations=[{k: c[k] for k in ('url', 'excerpt', 'provider')} for name in members for c in groups[name]],
                      true_from=max(dates) if dates and all(d is not None for d in dates) else None)
    groups = member_groups(field, result)
    origins = [{c['origin'] for c in group} for group in groups.values()]
    result.update(origins=sorted(set().union(*origins)) if origins else [],
                  corroborated=bool(origins) and all(len(o) >= 2 for o in origins), corroborated_since=None)
    return result


def classify(field, before, after):
    if field != 'investors':
        return temporal.classify(field, before, after)
    if before['value'] == after['value']:
        return None
    old, new = set(before['value'] or []), set(after['value'] or [])
    corrections = []
    for name in old ^ new:
        dated = [c['true_from'] for c in after['candidates'] if c['value'] == name and c['true_from'] is not None]
        corrections.append(name in new and bool(dated) and before['true_from'] is not None and min(dated) <= before['true_from'])
    return 'correction' if all(corrections) else 'change'


class Standing:
    """D4-6: threshold of current members within each present membership."""
    def __init__(self):
        self.members = {}
        self.index = 0

    def add(self, field, result, now):
        self.index += 1
        groups = member_groups(field, result)
        self.members = {key: self.members.get(key, {'origins': set(), 'qualified': None}) for key in groups}
        for key, group in groups.items():
            item = self.members[key]
            item['origins'].update(c['origin'] for c in group)
            if item['qualified'] is None and len(item['origins']) >= 2:
                item['qualified'] = (self.index, now)
        qualifies = bool(self.members) and all(m['qualified'] for m in self.members.values())
        cohort = max((m['qualified'] for m in self.members.values()), default=None) if qualifies else None
        result['corroborated_since'] = cohort[1] if cohort else None
        return result


class BudgetLedger:
    """Independent reservation arithmetic; no assumptions about product allocation order."""
    def __init__(self, batch_budget):
        self.limit = batch_budget
        self.builds, self.live = {}, {}
        self.closed = False

    @property
    def spent(self):
        return sum(self.builds.values())

    def reserve(self, call, build, cost):
        assert call not in self.live and type(cost) is int and cost >= 0
        if self.closed or self.builds.get(build, 0) + cost > 80:
            return False
        if self.spent + cost > self.limit:
            # D4-7: first shared-budget refusal closes all subsequent calls,
            # including a cheaper call or a later retry after an in-flight refund.
            self.closed = True
            return False
        self.builds[build] = self.builds.get(build, 0) + cost
        self.live[call] = (build, cost)
        return True

    def answer(self, call, refused=False):
        build, cost = self.live.pop(call)
        if refused:
            self.builds[build] -= cost

    def crash(self):
        # Unanswered reservations remain charged across restart.
        self.live.clear()


class Timeline:
    """Eight-field build model, reusing only independently derived pure rules."""
    def __init__(self, company):
        self.domain = company
        self.builds, self.seen, self.feed = [], {}, []
        self.history = {f: [] for f in FIELDS}
        self.current = {f: {**choose([], f), 'learned_at': None} for f in FIELDS}
        self.standing = {f: Standing() for f in FIELDS}

    def add(self, now, pages, spend=0, outcome='ready'):
        assert temporal.timestamp(now)
        record = dict(time=now, spend=spend, outcome=outcome)
        if outcome != 'ready':
            self.builds.append(record)
            return
        first = not any(b['outcome'] == 'ready' for b in self.builds)
        pages = deepcopy(pages)
        flat = []
        for p in pages:
            for candidate in p['candidates']:
                key = (candidate['field'], candidate.get('title'), temporal.identity(candidate['value']), candidate['url'], candidate['provider'])
                candidate['learned_at'] = self.seen.setdefault(key, now)
                candidate['retrieved_at'] = now
                flat.append(candidate)
        fields = {}
        for field in FIELDS:
            before = self.current[field]
            after = self.standing[field].add(field, choose(flat,field), now)
            change = classify(field,before,after)
            after['learned_at'] = None if after['value'] is None else now if change else before['learned_at']
            if change:
                kind = 'initial' if first and after['value'] is not None else change
                entry = {k: deepcopy(after[k]) for k in ('value','true_from','citations')}
                entry.update(type=kind,learned_at=now)
                self.history[field].append(entry)
                if kind != 'initial':
                    self.feed.append(dict(seq=len(self.feed)+1,domain=self.domain,field=field,type=kind,
                        **{'from':deepcopy(before['value']),'to':deepcopy(after['value'])},true_from=after['true_from'],learned_at=now))
            fields[field] = after
        self.current = fields
        record.update(pages=pages,fields=deepcopy(fields))
        self.builds.append(record)

    def snapshot(self, as_of):
        admitted = [b for b in self.builds if temporal.timestamp(b['time']) <= temporal.timestamp(as_of)]
        ready = [b for b in admitted if b['outcome'] == 'ready']
        if not ready:
            return None
        # Most recent timestamp, with build order resolving equal instants.
        last = max(enumerate(ready), key=lambda ib:(temporal.timestamp(ib[1]['time']),ib[0]))[1]
        return dict(fields=deepcopy(last['fields']),researched_at=last['time'],state='ready',spent_units=sum(b['spend'] for b in admitted))

    def values(self, true_at, as_of):
        assert temporal.valid_date(true_at)
        if self.snapshot(as_of) is None:
            return None
        by_url = {}
        for build in self.builds:
            if build['outcome'] != 'ready' or temporal.timestamp(build['time']) > temporal.timestamp(as_of):
                continue
            for version in build['pages']:
                previous = by_url.setdefault(version['url'],[])
                start = version['true_from']
                previous[:] = [] if start is None else [v for v in previous if v['true_from'] is None or v['true_from'] < start]
                previous.append(version)
        flat = []
        for versions in by_url.values():
            holding = [v for v in versions if v['true_from'] is not None and v['true_from'] <= true_at]
            if holding:
                flat.extend(max(holding,key=lambda v:v['true_from'])['candidates'])
        return {f:{k:v for k,v in choose(flat,f).items() if k in ('value','true_from','citations')} for f in FIELDS}
