"""Appendix A: when an excerpt supports a value. The only place that decides "supports"."""

import re
from decimal import Decimal
from functools import partial

FIELDS = ("legal_name", "hq_city", "ceo", "founded_year", "headcount_range", "funding_total")
# The members of the seventh field. For Appendix A each is a field of its own, with the
# format of `ceo` and its own statement phrases.
EXECUTIVE_TITLES = ("cfo", "coo", "cto")

STATEMENT_PHRASES = {
    "legal_name": ("legal name", "registered name", "registered as", "registered company",
                   "legal entity", "name of record"),
    "hq_city": ("headquartered in", "headquarters in", "head office in", "based in",
                "registered office in", "registered seat in"),
    "ceo": ("chief executive officer", "chief executive", "CEO"),
    "founded_year": ("founded", "founding", "established", "incorporated"),
    "headcount_range": ("employs", "employees", "staff", "people", "headcount", "workforce"),
    "funding_total": ("raised", "funding", "invested", "investment"),
    "cfo": ("chief financial officer", "CFO"),
    "coo": ("chief operating officer", "COO"),
    "cto": ("chief technology officer", "CTO"),
    "investors": ("investor", "investors", "led by", "backed by", "participated"),
}
# A run of two or more capitalised words ending in one of these names an investor.
INVESTOR_ENDINGS = ("Ventures", "Capital", "Partners", "Fund", "Investments", "Holdings",
                    "Equity")
# Directly after these, in a sentence with an amount, any run is an investor's name.
ROUND_LEADS = ("led by", "backed by")
NEGATING_PHRASES = ("in talks to", "plans to", "planning to", "wants to", "expects to",
                    "hopes to", "aims to", "seeking", "could", "would", "might", "reportedly",
                    "rumoured", "former", "formerly", "will become", "not")
LEGAL_SUFFIXES = ("Inc.", "Corp.", "LLC", "LLP", "L.P.", "Ltd", "Limited", "Pty Ltd", "plc",
                  "PLC", "GmbH", "AG", "KG", "SE", "AS", "A/S", "ASA", "AB", "Oy", "Oyj",
                  "B.V.", "N.V.", "S.A.", "S.A.S.", "S.L.", "S.r.l.", "S.p.A.", "s.r.o.",
                  "a.s.", "K.K.")
HEADCOUNT_BOUNDS = ((10, "1-10"), (50, "11-50"), (200, "51-200"), (500, "201-500"),
                    (1000, "501-1000"), (5000, "1001-5000"), (10000, "5001-10000"))
LARGEST_HEADCOUNT = "10001+"

ALNUM = r"[^\W_]"
NOT_BEFORE = rf"(?<!{ALNUM})"
NOT_AFTER = rf"(?!{ALNUM})"
WORD = re.compile(rf"{ALNUM}+")
SENTENCE_END = re.compile(r"[.!?][\"”’)]*(?=\s)")
DOTTED_SUFFIX_AT_END = re.compile(
    NOT_BEFORE + "(?:" + "|".join(re.escape(s) for s in LEGAL_SUFFIXES if s.endswith(".")) + r")\Z")
SUFFIX_AHEAD = re.compile(
    r",? (?:" + "|".join(re.escape(s) for s in sorted(LEGAL_SUFFIXES, key=len)) + ")" + NOT_AFTER)

DIGIT_CHUNK = re.compile(r"\d+(?:[.,]\d+)*")
NUMBER = re.compile(r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")
_CHUNK = r"(?P<number>\d+(?:[.,]\d+)*)"
AMOUNT_FORMS = tuple(re.compile(form, re.IGNORECASE) for form in (
    (rf"{NOT_BEFORE}(?:US\$|USD|\$) ?{_CHUNK}"
     rf"(?:(?: (?P<word>thousand|million|billion)|(?P<letter>mn|bn|k|m)){NOT_AFTER})?{NOT_AFTER}"),
    rf"{NOT_BEFORE}{_CHUNK}(?: (?P<word>thousand|million|billion))? (?:US )?dollars{NOT_AFTER}",
))
SCALES = {None: 1, "k": 10**3, "thousand": 10**3, "m": 10**6, "mn": 10**6,
          "million": 10**6, "bn": 10**9, "billion": 10**9}


def collapse(text):
    """Every run of whitespace written as one space, without surrounding whitespace."""
    return " ".join(text.split())


def sentences(prose):
    """A.1: the sentences of a prose, line by line."""
    found = []
    for line in prose.splitlines():
        start = 0
        for end in SENTENCE_END.finditer(line):
            dot = end.start() + 1
            if line[end.start()] == "." and DOTTED_SUFFIX_AT_END.search(line[:dot]):
                continue
            found.append(line[start:end.end()])
            start = end.end()
        found.append(line[start:])
    return [sentence.strip() for sentence in found if sentence.strip()]


def _phrase(text):
    return re.compile(NOT_BEFORE + re.escape(text) + NOT_AFTER, re.IGNORECASE)


STATEMENTS = {field: tuple(map(_phrase, phrases)) for field, phrases in STATEMENT_PHRASES.items()}
NEGATIONS = tuple(map(_phrase, NEGATING_PHRASES))


def company_name(domain):
    return domain.split(".")[0].replace("-", " ")


def _is_capitalised(word):
    return len(word) > 1 and word[0].isupper() and all(c.islower() for c in word[1:])


def _is_uppercase(word):
    return len(word) > 1 and all(c.isalpha() and c.isupper() for c in word)


def _capitalised_runs(text, joiners):
    """Maximal runs of capitalised words joined by one of `joiners`, as (start, end, words)."""
    runs = []
    for match in WORD.finditer(text):
        if not _is_capitalised(match.group()):
            continue
        if runs and text[runs[-1][1]:match.start()] in joiners:
            runs[-1] = (runs[-1][0], match.end(), runs[-1][2] + 1)
        else:
            runs.append((match.start(), match.end(), 1))
    return runs


def _legal_name_end(text, position):
    """Where the shortest legal name whose company name ends at `position` ends, or None."""
    while True:
        suffix = SUFFIX_AHEAD.match(text, position)
        if suffix:
            return suffix.end()
        if not text.startswith(" ", position):
            return None
        word = WORD.match(text, position + 1)
        if not word or not (_is_capitalised(word.group()) or _is_uppercase(word.group())):
            return None
        position = word.end()


def _legal_names(sentence, domain):
    values = []
    for name in (company_name(domain), domain):
        starts_at = re.compile(f"{NOT_BEFORE}(?={re.escape(name)}{NOT_AFTER})", re.IGNORECASE)
        for start in starts_at.finditer(sentence):
            end = _legal_name_end(sentence, start.start() + len(name))
            if end is not None:
                values.append(sentence[start.start():end])
    return values


def _hq_cities(sentence, _domain):
    runs = {start: end for start, end, _ in _capitalised_runs(sentence, (" ", "-"))}
    values = []
    for phrase in STATEMENTS["hq_city"]:
        for match in phrase.finditer(sentence):
            start = match.end() + 1
            if sentence[match.end():start] == " " and start in runs:
                values.append(sentence[start:runs[start]])
    return values


def _people(sentence, domain, title):
    remaining = sentence
    for pattern in (_phrase(company_name(domain)), *STATEMENTS[title]):
        remaining = pattern.sub("\0", remaining)
    return [remaining[start:end] for start, end, words in _capitalised_runs(remaining, (" ",))
            if words in (2, 3)]


def _amount_matches(sentence):
    return [match for form in AMOUNT_FORMS for match in form.finditer(sentence)
            if NUMBER.fullmatch(match["number"])]


def _amounts(sentence, _domain):
    values = []
    for match in _amount_matches(sentence):
        scale = match["word"] or match.groupdict().get("letter")
        dollars = Decimal(match["number"].replace(",", "")) * SCALES[scale and scale.lower()]
        if dollars == dollars.to_integral_value():
            values.append(int(dollars))
    return values


def _numbers_outside_amounts(sentence):
    amounts = [match.span() for match in _amount_matches(sentence)]
    for chunk in DIGIT_CHUNK.finditer(sentence):
        start, end = chunk.span()
        beside = sentence[max(start - 1, 0):start] + sentence[end:end + 1]
        if (NUMBER.fullmatch(chunk.group()) and not any(c.isalpha() for c in beside)
                and not any(start < last and first < end for first, last in amounts)):
            yield chunk.group()


def _years(sentence, _domain):
    return [int(n) for n in _numbers_outside_amounts(sentence)
            if len(n) == 4 and n.isdigit() and 1800 <= int(n) <= 2099]


def headcount_range(count):
    return next((label for top, label in HEADCOUNT_BOUNDS if count <= top), LARGEST_HEADCOUNT)


def _headcounts(sentence, _domain):
    counts = (n.replace(",", "") for n in _numbers_outside_amounts(sentence) if "." not in n)
    return [headcount_range(int(n)) for n in counts if int(n) >= 1]


def _investor_names(sentence, domain):
    """Every investor name in the sentence, in order. Occurrences of the company's name and
    of the statement phrases are blanked in place, so that they separate the words around
    them."""
    def blanked(text, pattern):
        return pattern.sub(lambda match: "\0" * len(match.group()), text)

    remaining = blanked(sentence, _phrase(company_name(domain)))
    for pattern in STATEMENTS["investors"]:
        remaining = blanked(remaining, pattern)
    runs = _capitalised_runs(remaining, (" ",))
    found = {start: remaining[start:end] for start, end, words in runs
             if words >= 2 and remaining[start:end].split(" ")[-1] in INVESTOR_ENDINGS}
    if _amount_matches(sentence):
        starts = {start: remaining[start:end] for start, end, _ in runs}
        for lead in ROUND_LEADS:
            for match in _phrase(lead).finditer(sentence):
                start = match.end() + 1
                if sentence[match.end():start] == " " and start in starts:
                    found[start] = starts[start]
    return list(dict.fromkeys(found[start] for start in sorted(found)))


VALUE_READERS = {"legal_name": _legal_names, "hq_city": _hq_cities,
                 "ceo": partial(_people, title="ceo"), "founded_year": _years,
                 "headcount_range": _headcounts, "funding_total": _amounts,
                 **{title: partial(_people, title=title) for title in EXECUTIVE_TITLES}}


def _statement(excerpt, domain, field):
    """The excerpt, collapsed, when it satisfies A.2's rules 1 to 4 for the field."""
    text = collapse(excerpt)
    if len(sentences(text)) != 1:
        return None
    if not any(_phrase(name).search(text) for name in (company_name(domain), domain)):
        return None
    if not any(phrase.search(text) for phrase in STATEMENTS[field]):
        return None
    if any(phrase.search(text) for phrase in NEGATIONS):
        return None
    return text


def supported_value(excerpt, domain, field):
    """A.2: the one value the excerpt supports for the field of the company, or None."""
    text = _statement(excerpt, domain, field)
    values = set(VALUE_READERS[field](text, domain)) if text else set()
    return values.pop() if len(values) == 1 else None


def supported_values(excerpt, domain, field):
    """Every value the excerpt supports for the field: for `investors`, each investor name
    it contains, in place of A.2's fifth rule; for any other field, at most one."""
    if field == "investors":
        text = _statement(excerpt, domain, field)
        return _investor_names(text, domain) if text else []
    value = supported_value(excerpt, domain, field)
    return [] if value is None else [value]
