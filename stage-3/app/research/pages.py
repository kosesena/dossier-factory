"""Pages: a served text's header and prose, the excerpts a citation may use, and the page's
kind, publication time and the date from which it says its facts hold."""

import re
from datetime import date, datetime
from urllib.parse import urlsplit

from .support import collapse, sentences
from .versions import utc_date

MAX_EXCERPT_CHARS = 500
KINDS = ("own", "filing", "news", "aggregator")
HEADER_LINE = re.compile(r"(?P<name>[^\W\d_]+(?:-[^\W\d_]+)*): ")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
RFC_3339 = re.compile(
    r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})")


def is_header_line(line):
    """`Name: value`, the name a capitalised word or several joined by `-`."""
    match = HEADER_LINE.match(line)
    return bool(match) and all(
        len(word) > 1 and word[0].isupper() and word[1:].islower()
        for word in match["name"].split("-"))


def _split(text):
    """The header lines of a served text, and its prose: all of it when the first line is
    not a header line."""
    lines = text.splitlines()
    if not lines or not is_header_line(lines[0]):
        return [], text
    end = next((i for i, line in enumerate(lines) if not line), len(lines))
    return lines[:end], "\n".join(lines[end + 1:])


def prose_of(text):
    return _split(text)[1]


def headers_of(text):
    """The header's values by name, the first of each name."""
    headers = {}
    for line in filter(is_header_line, _split(text)[0]):
        name, value = line.split(": ", 1)
        headers.setdefault(name, value.strip())
    return headers


def kind_of(text, url, domain):
    """The `Kind` header's value when it is a kind; else `own` on the company's own host
    and `aggregator` anywhere else."""
    kind = headers_of(text).get("Kind")
    if kind in KINDS:
        return kind
    return "own" if normalised_host(url) == domain else "aggregator"


def normalised_host(url):
    """A URL's host, normalised as a domain is."""
    host = (urlsplit(url).hostname or "").removesuffix(".")
    return host.removeprefix("www.")


def published_at(text):
    """The `Published` header as an RFC 3339 string with a numeric offset, or None."""
    value = headers_of(text).get("Published", "")
    if not RFC_3339.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value.upper()).isoformat()
    except ValueError:                  # a date or time that does not exist
        return None


def true_from(text):
    """The date of a valid `Effective: YYYY-MM-DD` header; else the UTC date of the
    publication time; else None."""
    value = headers_of(text).get("Effective", "")
    if DATE.fullmatch(value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:              # a date that does not exist
            pass
    return utc_date(published_at(text))


def as_excerpt(sentence):
    """The sentence as a citation excerpt, or None when it is too long or empty."""
    excerpt = collapse(sentence)
    return excerpt if 0 < len(excerpt) <= MAX_EXCERPT_CHARS else None


def excerpts(text):
    """The candidate excerpts of a page's text: the sentences of its prose, in order."""
    return [excerpt for sentence in sentences(prose_of(text)) if (excerpt := as_excerpt(sentence))]
