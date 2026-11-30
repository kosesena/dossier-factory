"""No import document makes the service fail: whatever one part of a valid export is
replaced by, the checks either accept it or answer with a client error, without
needing `import_document`'s backstop.

Run from the stage folder with the requirements installed:
    python -m unittest discover -s tests
"""

import copy
import unittest

from app.errors import ApiError
from app.snapshot import export_document, read_document
from test_history import as_stage3, researched, with_a_batch
from test_snapshot import document, stage1_document

JUNK = (None, True, 0, -1, 1.5, 10**30, "", "bogus", "not/a/domain", "http://[", "executives", "cfo", "ceo", "a.test",
        "2026-13-01", "0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59-01:00", "\ud800",
        [], [None], [{}], {}, {"bogus": 1}, {"field": "ceo"})
_REMOVE = object()


def places(node, path=()):
    """The path of every part of a document below its root."""
    items = node.items() if isinstance(node, dict) else enumerate(node) \
        if isinstance(node, list) else ()
    for key, child in items:
        yield (*path, key)
        yield from places(child, (*path, key))


def changed(document_, path, value):
    result = copy.deepcopy(document_)
    parent = result
    for key in path[:-1]:
        parent = parent[key]
    if value is _REMOVE:
        del parent[path[-1]]
    else:
        parent[path[-1]] = copy.deepcopy(value)
    return result


class RobustnessTest(unittest.TestCase):
    def test_no_replaced_part_crashes_an_import(self):
        shapes = {"stage 4": export_document(with_a_batch()),
                  "stage 3": as_stage3(export_document(researched())),
                  "stage 2": document(), "stage 1": stage1_document()}
        crashes = {}
        for shape, original in shapes.items():
            read_document(copy.deepcopy(original))  # control
            for path in places(original):
                for value in (*JUNK, _REMOVE):
                    try:
                        # What is accepted must also export.
                        export_document(read_document(changed(original, path, value)))
                    except ApiError as error:
                        if error.status >= 500:
                            crashes.setdefault((shape, type(error).__name__), (path, value))
                    except Exception as error:  # noqa: BLE001  any of these is a 500
                        key = (shape, type(error).__name__,
                               tuple(k for k in path if isinstance(k, str)))
                        crashes.setdefault(key, value if value is not _REMOVE else "removed")
        self.assertEqual(crashes, {})


if __name__ == "__main__":
    unittest.main()
