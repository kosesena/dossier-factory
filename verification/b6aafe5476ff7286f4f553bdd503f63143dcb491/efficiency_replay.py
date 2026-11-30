"""Stage 3 search sets over the sample corpus, epochs 0 and 1. Spend from the mock log.
Truth: every (field or executive title, value, url) that the browser text of the searchable
and research-cited pages supports, and each such page's true_from from its headers.
Usage: s3_experiment.py <stage-3 dir> [port]   (writes s3_outputs.json beside itself)"""
import asyncio, glob, json, os, sys, time, urllib.request
sys.path.insert(0, sys.argv[1] + "/app")
BASE = f"http://127.0.0.1:{sys.argv[2] if len(sys.argv) > 2 else 18711}"
os.environ.update(NIMBLE_API_KEY="local", NIMBLE_BASE_URL=BASE + "/nimble")
import research.build as build
from research import run_build
from research.pages import excerpts, true_from
from research.support import supported_value, FIELDS, EXECUTIVE_TITLES
S = "/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample"

def admin(path, body=None):
    req = urllib.request.Request(BASE + "/_mock" + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"X-Mock-Admin": "local-admin", "Content-Type": "application/json"})
    data = urllib.request.urlopen(req).read()
    return json.loads(data) if data else None

def served(page):                       # header lines as the mock renders them, then the browser text
    headers = [("Kind", page["kind"]), ("Published", page.get("published_at")), ("Effective", page.get("true_from"))]
    return "".join(f"{k}: {v}\n" for k, v in headers if v) + "\n" + page["text"]

def truth(company, epoch):
    dom = company["domain"]; pages = {p["url"]: p for p in company["pages"] if epoch in p["epochs"]}
    cited = {c["url"] for c in company.get("research", {}).get("nimble", {}).get(str(epoch), [])}
    found, dates = set(), {}
    for url, page in pages.items():
        if page.get("searchable", True) or url in cited:
            dates[url] = true_from(served(page))
            found |= {(n, v, url) for e in excerpts(page["text"]) for n in (*FIELDS, *EXECUTIVE_TITLES)
                      if (v := supported_value(e, dom, n)) is not None}
    return found, dates

ALL_QUERIES = ("chief financial officer CFO", "chief operating officer COO", "chief technology officer CTO")
CHOSEN_WORDING = build.WORDING_QUERIES
async def main():
    companies = [json.load(open(f)) for f in sorted(glob.glob(S + "/*.test.json"))]
    outputs = {}
    for key, name, queries in [("A", "A baseline: B2 + three executive searches", ALL_QUERIES),
                               ("B", "B cheaper: B2 searches only", ())]:
        build.WORDING_QUERIES = (*queries, *CHOSEN_WORDING)
        for epoch in (0, 1):
            total = got = lost = extra = wrong_dates = lost_execs = execs = 0; slow = 0.0; rows = []
            for company in companies:
                admin("/reset", {"epoch": epoch}); spent = []; t = time.time()
                out = await run_build(company["domain"], on_spend=spent.append, cancelled=lambda: False)
                slow = max(slow, time.time() - t)
                logged = sum(c["cost"] for c in admin("/log")["calls"]); assert logged == sum(spent) <= 80
                have = {((c.get("title") or f), c["value"], c["url"]) for f, x in out.fields.items() for c in x["candidates"]}
                in_versions = {((c.get("title") or c["field"]), c["value"], c["url"]) for v in out.versions for c in v["candidates"]}
                assert in_versions == have
                want, dates = truth(company, epoch)
                bad_dates = [(v["url"], v["true_from"]) for v in out.versions if v["url"] in dates and v["true_from"] != dates[v["url"]]]
                missing = want - have
                total += logged; got += len(have & want); lost += len(missing); extra += len(have - want); wrong_dates += len(bad_dates)
                execs += sum(n in EXECUTIVE_TITLES for n, _, _ in have & want); lost_execs += sum(n in EXECUTIVE_TITLES for n, _, _ in missing)
                rows.append(f"  {company['domain']}: units={logged} versions={len(out.versions)} candidates={len(have & want)}/{len(want)} members={len(out.fields['executives']['value'] or [])} lost={sorted((n, u) for n, _, u in missing)} unsupported={sorted(have - want)} wrong_dates={bad_dates}")
                outputs.setdefault(key, {}).setdefault(str(epoch), {})[company["domain"]] = {"units": logged, "fields": out.fields, "versions": out.versions}
            print(f"{name} [epoch {epoch}]: units={total} mean={total/len(companies):.1f} correct candidates={got} (executive {execs}) lost={lost} (executive {lost_execs}) unsupported={extra} wrong version dates={wrong_dates} units/correct={total/max(got,1):.2f} slowest={slow:.2f}s")
            print("\n".join(rows))
    json.dump(outputs, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "s3_outputs.json"), "w"), indent=1, sort_keys=True)
asyncio.run(main())
