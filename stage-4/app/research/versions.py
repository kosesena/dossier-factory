"""Page versions: which of them hold on a date, and the values their candidates give.

A page version is what one ready build gathered from one URL: `{url, true_from,
candidates}`, each candidate naming its `field` (and `title`, for `executives`) and its
page's `origin`. Pure; the
caller passes the versions its ready builds gathered, in build order.
"""

from datetime import UTC, datetime

from .selection import FIELD_ORDER, select, select_executives, select_investors

SELECTIONS = {"executives": select_executives, "investors": select_investors}


def utc_date(published_at):
    """The date, in UTC, of an RFC 3339 timestamp; None for None."""
    if published_at is None:
        return None
    return datetime.fromisoformat(published_at).astimezone(UTC).date().isoformat()


def versions_holding(versions, true_at):
    """The versions that hold on the date `true_at` (`YYYY-MM-DD`), at most one a URL.

    A later version of a URL replaces every earlier one dated on or after its own date, and
    one with no date replaces every earlier one. The latest earlier version left stops
    holding on the later one's date, so what is left of a URL's versions has rising dates
    and each holds until the next begins. A version with no date holds on none.
    """
    left = {}
    for version in versions:
        start = version["true_from"]
        kept = [] if start is None else [
            earlier for earlier in left.get(version["url"], ())
            if earlier["true_from"] is None or earlier["true_from"] < start]
        left[version["url"]] = [*kept, version]
    holding = []
    for of_url in left.values():
        begun = [v for v in of_url if v["true_from"] is not None and v["true_from"] <= true_at]
        holding += begun[-1:]
    return holding


def values_at(versions, true_at):
    """Each field's `value`, `true_from` and `citations` from the candidates of the
    versions holding on `true_at`."""
    candidates = [c for version in versions_holding(versions, true_at)
                  for c in version["candidates"]]
    fields = {}
    for name in FIELD_ORDER:
        field = SELECTIONS.get(name, select)([c for c in candidates if c["field"] == name])
        fields[name] = {key: field[key] for key in ("value", "true_from", "citations")}
    return fields
