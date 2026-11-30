"""What an origin may be (stage-4 spec, Origins).

An origin is a domain: one a header names, normalised as a company's is, or the
host of a URL, the page's own or the one it names as its original, in the form
research gives it (`lineage.url_host`). A URL's host need not be a well-formed
domain (`localhost`, an underscore, a backslash, an IPv6 address). A build stores
what research derived, unchanged, and an import must accept all of it.
"""

import ipaddress

from app.domains import is_host_name
from app.research.lineage import url_host
from app.research.pages import normalised_host

# Characters that end or delimit a URL's host, so no host holds one.
_NOT_IN_A_HOST = frozenset("/?#@[]")


def host_origin(url: str) -> str:
    """The origin an earlier stage's candidate takes from its URL (D4-1, D4-12): the
    one research would give that host. A URL research has no host for keeps what can
    be read of it, so that its export still loads."""
    host = url_host(url)
    if host:
        return host
    try:
        return normalised_host(url) or url
    except ValueError:  # not a URL a host can be read from
        return url


def _is_url_host(text: str) -> bool:
    if ":" in text:
        try:
            ipaddress.IPv6Address(text.partition("%")[0])
        except ValueError:
            return False
        return True
    return bool(text) and text == text.lower() and not text.endswith(".") and not any(
        character.isspace() or character in _NOT_IN_A_HOST for character in text)


def is_origin(origin: str, page_url: str) -> bool:
    """Whether a candidate of the page at `page_url` may have this origin."""
    return origin == host_origin(page_url) or is_host_name(origin) or _is_url_host(origin)
