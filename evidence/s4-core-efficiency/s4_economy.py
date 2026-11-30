"""Stage-4 research over the sample corpus: spend (mock log) and correct fields (key.json
`expected` for stage 4), per epoch. Usage: s4_economy.py <stage-4 dir> [port] [out.json]"""
import asyncio, glob, json, os, sys, time, urllib.request
sys.path.insert(0, sys.argv[1] + "/app")
BASE = f"http://127.0.0.1:{sys.argv[2] if len(sys.argv) > 2 else 18711}"
os.environ.update(NIMBLE_API_KEY="local", NIMBLE_BASE_URL=BASE + "/nimble")
from research import run_build
S = "/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample"
FIELDS = ("legal_name", "hq_city", "ceo", "founded_year", "headcount_range", "funding_total", "executives", "investors")

def admin(path, body=None):
    req = urllib.request.Request(BASE + "/_mock" + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"X-Mock-Admin": "local-admin", "Content-Type": "application/json"})
    data = urllib.request.urlopen(req).read()
    return json.loads(data) if data else None

def right(name, got, want):
    if isinstance(want, dict) and "list" in want:
        key = lambda x: json.dumps(x, sort_keys=True)
        return sorted(map(key, got or [])) == sorted(map(key, want["list"]))
    if isinstance(want, list):
        return got in want
    return got == want

async def measure(key, epochs=("0", "1"), run=run_build):
    result = {}
    for epoch in epochs:
        total = correct = scored = 0; slow = 0.0; rows = []; kinds = {}
        for path in sorted(glob.glob(S + "/*.test.json")):
            company = json.load(open(path)); domain = company["domain"]
            expected = key.get(domain, {}).get("expected", {}).get("4", {}).get(epoch)
            if expected is None: continue
            admin("/reset", {"epoch": int(epoch)}); spent = []; t = time.time()
            out = await run(domain, on_spend=spent.append, cancelled=lambda: False)
            slow = max(slow, time.time() - t)
            calls = admin("/log")["calls"]; logged = sum(c["cost"] for c in calls); assert logged == sum(spent) <= 80, (logged, sum(spent))
            wrong = {n: (out.fields[n]["value"], expected.get(n)) for n in FIELDS if not right(n, out.fields[n]["value"], expected.get(n))}
            total += logged; scored += len(FIELDS); correct += len(FIELDS) - len(wrong)
            rows.append(f"  {domain}: units={logged} correct={len(FIELDS)-len(wrong)}/8 versions={len(out.versions)}" + (f" wrong={wrong}" if wrong else ""))
            result[f"{epoch}/{domain}"] = {"units": logged, "fields": out.fields, "versions": out.versions, "wrong": sorted(wrong),
                                           "calls": calls}
        print(f"[epoch {epoch}] units={total} correct fields={correct}/{scored} units/correct={total/max(correct,1):.2f} slowest={slow:.2f}s")
        print("\n".join(rows))
    return result

if __name__ == "__main__":
    key = json.load(open(S + "/key.json"))
    result = asyncio.run(measure(key))
    if len(sys.argv) > 3:
        json.dump(result, open(sys.argv[3], "w"), indent=1, sort_keys=True, default=str)
