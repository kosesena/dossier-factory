"""The service clock of spec §3.4 and RFC 3339 parsing."""

import re
from datetime import datetime, timezone

_RFC3339 = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt ][0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?"
    r"([Zz]|[+-][0-9]{2}:[0-9]{2})"
)


def parse_timestamp(text: str) -> datetime | None:
    if not _RFC3339.fullmatch(text):
        return None
    try:
        return datetime.fromisoformat(text.upper())
    except ValueError:
        return None


class Clock:
    """Follows system time until first set; afterwards moves only when set."""

    def __init__(self):
        self._frozen: datetime | None = None

    def now(self) -> datetime:
        return self._frozen or datetime.now(timezone.utc)

    def timestamp(self) -> str:
        return self.now().isoformat()

    def set(self, now: datetime) -> None:
        self._frozen = now
