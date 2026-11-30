"""Changes and corrections: the history entry a ready build adds for a field.

Pure. `before` and `after` are the stored fields (selection's shape) as they stood before
the build and as it leaves them. Every `change` and `correction` also goes to the feed.
"""

from .selection import member_true_from


def entry_type(name, before, after, *, first_ready):
    """`initial`, `change`, `correction`, or None when the build adds nothing for the
    field. `first_ready`: the dossier's first build to complete ready."""
    if first_ready:
        return None if after["value"] is None else "initial"
    if name == "executives":
        return _executives_type(_members(before), _members(after))
    if name == "investors":
        return _investors_type(before, after)
    if _same(before["value"], after["value"]):
        return None
    corrected = (before["value"] is not None and after["value"] is not None
                 and _on_or_before(after["true_from"], before["true_from"]))
    return "correction" if corrected else "change"


def _same(one, other):
    """Equal as JSON values, strings without surrounding whitespace."""
    if isinstance(one, str) and isinstance(other, str):
        return one.strip() == other.strip()
    return type(one) is type(other) and one == other


def _on_or_before(new, old):
    return new is not None and old is not None and new <= old


def _members(field):
    """Each title's selected candidate."""
    return {c["title"]: c for c in field["candidates"] if c["selected"]}


def _investors_type(before, after):
    """Typed by name: a name added is a correction when its date is on or before the
    earlier value's; a name removed never is. The entry is a correction when every name in
    one value alone is one."""
    earlier = {name.strip() for name in before["value"] or ()}
    later = {name.strip() for name in after["value"] or ()}
    if earlier == later:
        return None
    corrected = not earlier - later and all(
        _on_or_before(
            member_true_from([c for c in after["candidates"] if c["value"].strip() == name]),
            before["true_from"])
        for name in later - earlier)
    return "correction" if corrected else "change"


def _executives_type(before, after):
    """Typed by title: a title differs when one side alone has it, or the names differ. The
    entry is a correction when every differing title is one."""
    differing = [title for title in before.keys() | after.keys()
                 if title not in before or title not in after
                 or not _same(before[title]["value"], after[title]["value"])]
    if not differing:
        return None
    corrected = all(
        title in before and title in after
        and _on_or_before(after[title].get("true_from"), before[title].get("true_from"))
        for title in differing)
    return "correction" if corrected else "change"
