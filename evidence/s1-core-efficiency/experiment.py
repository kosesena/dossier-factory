"""Run the engine and strategy variants over the sample corpus; score against corpus evidence."""
import asyncio, glob, json, os, sys, time, urllib.request
ROOT = sys.argv[1] if len(sys.argv) > 1 else "/Users/kosesena/Desktop/dossier-factory/band-work/run-4/wt-core/stage-1"
sys.path.insert(0, ROOT + "/app")
BASE = "http://127.0.0.1:18711"
os.environ.update(NIMBLE_API_KEY="local", NIMBLE_BASE_URL=BASE + "/nimble")
from research import run_build
from research.build import Evidence, FIELD_QUERIES
from research.providers import Gateway, Claim
from research.support import supported_value, FIELDS
from research.pages import excerpts
S = "/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample"

def admin(path, body=None):
    req = urllib.request.Request(BASE + "/_mock" + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"X-Mock-Admin": "local-admin", "Content-Type": "application/json"})
    data = urllib.request.urlopen(req).read()
    return json.loads(data) if data else None

def truth(company):
    """(field, value) pairs the evidence supports: searchable pages plus research claims (epoch 0)."""
    dom, found = company["domain"], set()
    for page in company["pages"]:
        if 0 in page["epochs"] and page.get("searchable", True):
            found |= {(f, v) for e in excerpts(page.get("static_text") or page["text"]) for f in FIELDS
                      if (v := supported_value(e, dom, f)) is not None}
    for c in company.get("research", {}).get("nimble", {}).get("0", []):
        e = Evidence(dom); e.add_claim(Claim(c["field"], c["value"], c["url"], c["excerpt"]))
        found |= {(f, x["value"]) for f, x in e.fields().items() if x["value"] is not None}
    return found

async def all_queries(domain, *, on_spend, cancelled):
    """Variant B: lite+extract, but all six field searches up front and research always."""
    gateway, evidence = Gateway(on_spend, cancelled), Evidence(domain)
    lists = await asyncio.gather(gateway.search(domain), *(gateway.search(f"{domain} {q}") for q in FIELD_QUERIES.values()))
    urls = list(dict.fromkeys(u for l in lists for u in l or ()))
    for url, text in zip(urls, await asyncio.gather(*(gateway.extract(u, keep=25) for u in urls))):
        if text: evidence.add_page(url, text)
    for claim in await gateway.research(domain): evidence.add_claim(claim)
    return type("O", (), {"ok": gateway.succeeded, "fields": evidence.fields()})

async def fast_search(domain, *, on_spend, cancelled):
    """Variant A (naive baseline): fast-depth searches (5 units), no extracts, research always."""
    gateway, evidence = Gateway(on_spend, cancelled), Evidence(domain)
    queries = [domain] + [f"{domain} {q}" for q in FIELD_QUERIES.values()]
    async def one(q):
        return await gateway._call(5, attempt=lambda: gateway._router.search(q, search_depth="fast", max_results=10, data_apis=False))
    for resp in await asyncio.gather(*map(one, queries)):
        for r in resp.results if resp else []: evidence.add_page(r.url, r.content)
    for claim in await gateway.research(domain): evidence.add_claim(claim)
    return type("O", (), {"ok": gateway.succeeded, "fields": evidence.fields()})

async def no_research(domain, *, on_spend, cancelled):
    """Variant D: C without the research run."""
    original = Gateway.research
    async def none(self, domain): return []
    Gateway.research = none
    try: return await run_build(domain, on_spend=on_spend, cancelled=cancelled)
    finally: Gateway.research = original

async def main():
    companies = [json.load(open(f)) for f in sorted(glob.glob(S + "/*.test.json"))]
    for name, strategy in [("A fast-search", fast_search), ("B lite+extract all", all_queries), ("C staged (chosen)", run_build), ("D staged, no research", no_research)]:
        total = correct = lost = wrong = 0; worst = 0; slow = 0.0; rows = []
        for company in companies:
            admin("/reset", {}); spent = []; t = time.time()
            out = await strategy(company["domain"], on_spend=spent.append, cancelled=lambda: False)
            slow = max(slow, time.time() - t)
            logged = sum(c["cost"] for c in admin("/log")["calls"])
            assert logged == sum(spent), (company["domain"], logged, sum(spent))
            known = {(f, x["value"]) for f, x in out.fields.items() if x["status"] == "known"}
            expected = truth(company)
            missing = {f for f, _ in expected} - {f for f, _ in known}
            correct += len(known & expected); wrong += len(known - expected); lost += len(missing)
            total += logged; worst = max(worst, logged)
            rows.append(f"  {company['domain']}: units={logged} known={len(known)} lost={sorted(missing)} unsupported={sorted(known - expected)}")
        print(f"{name}: units total={total} mean={total/len(companies):.1f} max={worst} correct={correct} lost={lost} unsupported={wrong} units/correct={total/correct:.2f} slowest={slow:.2f}s")
        print("\n".join(rows))
asyncio.run(main())
