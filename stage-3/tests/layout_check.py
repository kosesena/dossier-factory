"""Checks every screen's card grid in a real browser: one column on a phone, two on a
tablet, more than one on a desktop, and never a horizontal scroll.

It REPLACES the target service's state through /_test/*, so point it only at a
throwaway instance. No provider is called. Needs `pip install playwright` and
`playwright install chromium`, which the service itself does not.

    python tests/layout_check.py http://127.0.0.1:8080 [screenshot-directory]
"""

import json
import sys
import urllib.request

from playwright.sync_api import sync_playwright

# width -> (fewest columns, most columns, screenshot suffix)
WIDTHS = {375: (1, 1, "narrow"), 599: (1, 1, None), 600: (2, 2, None), 768: (2, 2, "tablet"),
          1023: (2, 2, None), 1280: (2, 12, "wide")}
NOW = "2026-03-01T09:00:00+00:00"
USER = {"id": "u_ada", "email": "ada@example.com", "password": "correct horse",
        "display_name": "Ada"}
FIELDS = ("legal_name", "hq_city", "ceo", "founded_year", "headcount_range", "funding_total")
# Columns are the distinct left edges of the cards that do not span the whole page.
MEASURE = """() => {
  const page = document.querySelector("main").getBoundingClientRect().width;
  const cards = [...document.querySelectorAll("main .card")].map((n) => n.getBoundingClientRect());
  const narrow = cards.filter((r) => r.width < page * 0.75);
  const lefts = new Set(narrow.map((r) => Math.round(r.left)));
  const outside = [...document.querySelectorAll("main .card, main .chip, main blockquote, main a")]
    .filter((n) => n.getBoundingClientRect().right > innerWidth + 1).length;
  return { columns: Math.max(lefts.size, 1), scroll: document.documentElement.scrollWidth, outside };
}"""


def call(base, method, path, body=None):
    request = urllib.request.Request(
        base + path, None if body is None else json.dumps(body).encode(), method=method)
    with urllib.request.urlopen(request, timeout=10) as response:
        text = response.read()
    return json.loads(text) if text else None


def candidate(value, url, kind, selected):
    return {"value": value, "url": url, "excerpt": f"A long supporting sentence saying {value}.",
            "provider": "nimble", "kind": kind, "published_at": None, "retrieved_at": NOW,
            "selected": selected}


def field(*candidates):
    """A field whose candidates are given in the order the selection rule ranks them."""
    if not candidates:
        return {"value": None, "status": "unknown", "citations": [], "candidates": []}
    value = candidates[0]["value"]
    return {"value": value,
            "status": "known" if all(c["value"] == value for c in candidates) else "contested",
            "citations": [{k: c[k] for k in ("url", "excerpt", "provider")}
                          for c in candidates if c["value"] == value],
            "candidates": list(candidates)}


def dossier(number, domain, outcome):
    own = f"https://{domain}/about"
    other = f"https://registry.test/companies/{domain}/a-long-path-that-has-to-wrap"
    values = {"legal_name": "Example Holdings, Inc.", "hq_city": "Lisbon", "ceo": "Dana Ruiz",
              "founded_year": 2014, "headcount_range": "51-200"}
    fields = {name: field(candidate(value, own, "own", True)) for name, value in values.items()}
    fields["ceo"] = field(candidate("Dana Ruiz", own, "own", True),
                          candidate("Sam Ortiz", other, "aggregator", False))
    fields["funding_total"] = field()
    if outcome == "failed":
        fields = {name: field() for name in FIELDS}
    return {"dossier_id": f"d_{number}", "domain": domain, "outcome": outcome,
            "researched_at": NOW if outcome == "ready" else None, "spent_units": 34,
            "fields": fields}


def seed(base, dossiers):
    """Import the dossiers as a stage-2 export, which is the simplest one to write."""
    call(base, "POST", "/_test/reset", {"now": NOW, "users": [USER]})
    exported = call(base, "GET", "/_test/export")
    exported["state"] = {"schema": 2, "users": exported["state"]["users"], "tokens": {},
                         "dossiers": dossiers, "idempotency": []}
    call(base, "POST", "/_test/import", exported)


def check(base, shots):
    full = [dossier(1, "acme.test", "ready"), dossier(2, "beta-labs.test", "ready"),
            dossier(3, "gamma.test", "failed")]
    # label -> (path, test id that shows the screen has rendered)
    populated = {"list": ("/", "dossier-list"), "dossier": ("/dossiers/acme.test", "field-ceo"),
                 "evidence": ("/dossiers/acme.test/evidence", "evidence-ceo"),
                 "contested": ("/contested", "contested-list"),
                 "failed": ("/dossiers/gamma.test", "field-ceo"),
                 "not-found": ("/dossiers/none.test", "dossier-not-found"),
                 "evidence-not-found": ("/dossiers/none.test/evidence", "dossier-not-found"),
                 "login": ("/login", "login-submit"), "signup": ("/signup", "signup-submit")}
    empty = {"empty-list": ("/", "empty-dossiers"),
             "empty-contested": ("/contested", "empty-contested")}
    failures = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for dossiers, screens in ((full, populated), ([], empty)):
            seed(base, dossiers)
            page = browser.new_page()
            page.goto(base + "/login")
            page.get_by_test_id("login-email").fill(USER["email"])
            page.get_by_test_id("login-password").fill(USER["password"])
            page.get_by_test_id("login-submit").click()
            page.get_by_test_id("current-user").wait_for()
            for label, (path, ready) in screens.items():
                for width, (fewest, most, suffix) in WIDTHS.items():
                    page.set_viewport_size({"width": width, "height": 900})
                    page.goto(base + path)
                    page.get_by_test_id(ready).wait_for()
                    got = page.evaluate(MEASURE)
                    if not (fewest <= got["columns"] <= most and got["scroll"] <= width
                            and not got["outside"]):
                        failures.append(f"{label} at {width}px: {got}")
                    if shots and suffix:
                        page.screenshot(path=f"{shots}/{label}-{suffix}.png", full_page=True)
            page.close()
        browser.close()
    print("\n".join(failures) or "ALL PASS")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(check(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
