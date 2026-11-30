"""What an origin may be (stage-4 spec, Origins).

An origin is a domain: one a header names, or the host of a URL, the page's own or
the one it names as its original. Research alone decides what such a host looks
like, so an import accepts what research can record (`lineage.is_emittable`) and
has no rules of its own about characters. The one other origin the service stores
is what an upgrade keeps for a candidate whose URL has no host research can use.
"""

from app.research.lineage import is_emittable, url_host
from app.research.pages import normalised_host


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


def is_origin(origin: str, page_url: str) -> bool:
    """Whether a candidate of the page at `page_url` may have this origin."""
    return is_emittable(origin) or (
        not url_host(page_url) and origin == host_origin(page_url))
