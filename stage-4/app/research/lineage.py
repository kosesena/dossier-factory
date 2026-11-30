"""Lineage header lines: who publishes a page, what kind it counts as, and its origin."""

import re

from .pages import KINDS, headers_of, normalised_host

MAX_CANONICAL_STEPS = 3
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
URL = re.compile(r"https?://\S+", re.IGNORECASE)


def _domain(written):
    """A header's domain normalised as a company's is, or None when it is not one."""
    domain = written.strip().lower().removesuffix(".").removeprefix("www.")
    labels = domain.split(".")
    valid = len(domain) <= 253 and len(labels) > 1 and all(map(LABEL.fullmatch, labels))
    return domain if valid else None


def registrant_of(text, url):
    """The `Registrant` header's domain, or the host of the page's own URL."""
    return _domain(headers_of(text).get("Registrant", "")) or normalised_host(url)


def is_lookalike(text, url):
    """A page that states `Kind: own` under a registrant other than its own host."""
    return headers_of(text).get("Kind") == "own" and (
        registrant_of(text, url) != normalised_host(url))


def kind_of(text, url, domain):
    """The page's kind for the company. Stated or by default (its own host), a page is
    `own` only when its registrant is the company; otherwise it is an `aggregator`."""
    stated = headers_of(text).get("Kind")
    kind = stated if stated in KINDS else (
        "own" if normalised_host(url) == domain else "aggregator")
    if kind == "own" and registrant_of(text, url) != domain:
        return "aggregator"
    return kind


def _canonical(text, url):
    """The URL of the original this page says it copies, or None. A line from which no host
    can be read is ignored."""
    canonical = headers_of(text).get("Canonical", "")
    if canonical == url or not URL.fullmatch(canonical):
        return None
    try:
        return canonical if normalised_host(canonical) else None
    except ValueError:                  # not a URL after all
        return None


async def origin_of(url, text, domain, obtain, steps=0):
    """The page's origin: the domain that first published it, by the first rule that
    applies. `await obtain(url)` gives an original's served text, or None when no provider
    serves it. At most three `Canonical` URLs are followed in a row."""
    first_publisher = _domain(headers_of(text).get("First-Published-By", ""))
    if first_publisher:
        return first_publisher
    canonical = _canonical(text, url)
    if canonical:
        original = await obtain(canonical) if steps < MAX_CANONICAL_STEPS else None
        if original is None:
            return normalised_host(canonical)
        return await origin_of(canonical, original, domain, obtain, steps + 1)
    return domain if is_lookalike(text, url) else registrant_of(text, url)
