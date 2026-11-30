"""Domain normalisation and validation (spec §4)."""

import re

from app.errors import invalid

_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_HOST = re.compile(rf"{_LABEL}(?:\.{_LABEL})+")


def normalise_domain(text: str) -> str:
    domain = text.strip().lower().removesuffix(".").removeprefix("www.")
    if len(domain) > 253 or not _HOST.fullmatch(domain):
        raise invalid("domain is not a valid host name.")
    return domain
