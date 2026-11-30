"""Stage 2: reading strategies over the sample corpus. Spend from the mock log; correctness
against every candidate the browser text of the evidence supports (page `text` at epoch 0,
searchable pages plus research-cited pages). Usage: s2_experiment.py <stage-2 dir> [port]"""
import asyncio, glob, json, os, sys, time, urllib.request
sys.path.insert(0, sys.argv[1] + "/app")
BASE = f"http://127.0.0.1:{sys.argv[2] if len(sys.argv) > 2 else 18711}"
os.environ.update(NIMBLE_API_KEY="local", NIMBLE_BASE_URL=BASE + "/nimble")
import research.build as build
from research import run_build
from research.pages import excerpts
from research.support import supported_value, FIELDS
S = "/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample"

def admin(path, body=None):
    req = urllib.request.Request(BASE + "/_mock" + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"X-Mock-Admin": "local-admin", "Content-Type": "application/json"})
    data = urllib.request.urlopen(req).read()
    return json.loads(data) if data else None

def truth(company):
    dom = company["domain"]; pages = {p["url"]: p for p in company["pages"] if 0 in p["epochs"]}
    cited = {c["url"] for c in company.get("research", {}).get("nimble", {}).get("0", [])}
    found = set()
    for url, page in pages.items():
        if page.get("searchable", True) or url in cited:
            found |= {(f, v, url) for e in excerpts(page["text"]) for f in FIELDS
                      if (v := supported_value(e, dom, f)) is not None}
    return found

ORDER = build.reading_order
def skip_pages_that_show_nothing(searches, domain, cited):
    """Variant C: the committed order without the pages of its last class."""
    snippets = {}
    for search in searches:
        for url, snippet in search:
            snippets.setdefault(url, []).append(snippet)
    return [u for u in ORDER(searches, domain, cited)
            if build.reading_class(u, snippets.get(u, []), domain, cited) != build.NOTHING]

def unranked_render_all(searches, domain, cited):
    """Variant A, the naive baseline: every gathered URL in the order the searches returned them."""
    urls = [r[0] for s in searches for r in s]
    return list(dict.fromkeys(urls + sorted(cited)))

async def main():
    companies = [json.load(open(f)) for f in sorted(glob.glob(S + "/*.test.json"))]
    outputs = {}
    for key, name, order in [("A", "A render every gathered URL, search order (baseline)", unranked_render_all),
                             ("B2", "B2 chosen: every gathered URL, best first, while units last (same order as the earlier B)", ORDER),
                             ("C", "C cheaper, not qualified: best first, skip pages that show nothing", skip_pages_that_show_nothing)]:
        build.reading_order = order
        total = got = lost = extra = fields_ok = 0; worst = 0; slow = 0.0; rows = []
        for company in companies:
            admin("/reset", {}); spent = []; t = time.time()
            out = await run_build(company["domain"], on_spend=spent.append, cancelled=lambda: False)
            slow = max(slow, time.time() - t)
            log = admin("/log")["calls"]; logged = sum(c["cost"] for c in log)
            assert logged == sum(spent) <= 80, (company["domain"], logged, sum(spent))
            have = {(f, c["value"], c["url"]) for f, x in out.fields.items() for c in x["candidates"]}
            want = truth(company)
            total += logged; worst = max(worst, logged); got += len(have & want); lost += len(want - have); extra += len(have - want)
            from research.selection import select
            known = sum(out.fields[f]["status"] != "unknown" for f in FIELDS)
            contested = sum(out.fields[f]["status"] == "contested" for f in FIELDS)
            rendered = sum(len(c["urls"]) for c in log if c["method"] == "extract")
            rows.append(f"  {company['domain']}: units={logged} rendered={rendered} candidates={len(have & want)}/{len(want)} fields={known} contested={contested} lost={sorted((f, u) for f, _, u in want - have)} unsupported={sorted(have - want)}")
            outputs.setdefault(key, {})[company["domain"]] = {"units": logged, "fields": out.fields}
        print(f"{name}: units total={total} mean={total/len(companies):.1f} max={worst} correct candidates={got} lost={lost} unsupported={extra} units/correct candidate={total/max(got,1):.2f} slowest={slow:.2f}s")
        print("\n".join(rows))
    build.reading_order = ORDER
    json.dump(outputs, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "s2_outputs.json"), "w"), indent=1, sort_keys=True)
asyncio.run(main())
