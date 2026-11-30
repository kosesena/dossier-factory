"""Baseline against reduced-work variants over all 12 sample companies, epochs 0 and 1:
units, correct fields where the key has them, and what each variant changes in any
company's candidates, field values and corroboration. The output file holds, per variant,
epoch and company, the units and paid calls from the mock's log, all eight fields and every
page version.
Usage: s4_variant.py <stage-4 dir> [port] [out.json]"""
import asyncio, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import s4_economy as eco
import research.build as build

KEY = json.load(open(eco.S + "/key.json"))
FULL = build.reading_order
SEARCHES = build.WORDING_QUERIES
def skip_nothing(*args):
    return [(u, c) for u, c in FULL(*args) if c != build.NOTHING]

VARIANTS = {
    "A baseline (render all while units last)": (FULL, SEARCHES),
    "B skip pages whose whole snippet shows nothing": (skip_nothing, SEARCHES),
    "C baseline without the three wording searches": (FULL, ()),
    "D B without the three wording searches": (skip_nothing, ()),
}

async def everything(run_order, wording):
    build.reading_order, build.WORDING_QUERIES = run_order, wording
    out = {}
    for epoch in ("0", "1"):
        for path in sorted(glob.glob(eco.S + "/*.test.json")):
            domain = json.load(open(path))["domain"]
            eco.admin("/reset", {"epoch": int(epoch)}); spent = []
            result = await eco.run_build(domain, on_spend=spent.append, cancelled=lambda: False)
            calls = eco.admin("/log")["calls"]
            logged = sum(c["cost"] for c in calls); assert logged == sum(spent) <= 80
            expected = KEY.get(domain, {}).get("expected", {}).get("4", {}).get(epoch)
            paid = [{key: c[key] for key in ("method", "cost", "status", "query", "urls")}
                    for c in calls if c["cost"]]
            out[f"{epoch}/{domain}"] = {"units": logged, "calls": paid, "fields": result.fields,
                                        "versions": result.versions, "expected": expected}
    return out

def candidates(field):
    return {(c.get("title"), c["value"], c["url"], c["origin"]) for c in field["candidates"]}

async def main():
    results = {name: await everything(*setup) for name, setup in VARIANTS.items()}
    base = results[next(iter(VARIANTS))]
    summary = {}
    for name, runs in results.items():
        units = sum(r["units"] for r in runs.values())
        scored = [(n, eco.right(n, r["fields"][n]["value"], r["expected"].get(n)))
                  for r in runs.values() if r["expected"] for n in eco.FIELDS]
        correct = sum(ok for _, ok in scored)
        keyed_units = sum(r["units"] for r in runs.values() if r["expected"])
        known = sum(f["value"] is not None for r in runs.values() for f in r["fields"].values())
        total = sum(len(candidates(f)) for r in runs.values() for f in r["fields"].values())
        lost, gained, changed = [], 0, []
        for at, r in runs.items():
            for field_name, field in r["fields"].items():
                before = base[at]["fields"][field_name]
                lost += [(at, field_name, *c[1:3]) for c in candidates(before) - candidates(field)]
                gained += len(candidates(field) - candidates(before))
                for key in ("value", "status", "origins", "corroborated"):
                    if field[key] != before[key]:
                        changed.append((at, field_name, key, before[key], field[key]))
        print(f"{name}\n  units all 24 builds={units} (mean {units/24:.1f}); keyed: {correct}/{len(scored)} correct, "
              f"{keyed_units/correct:.2f} units/correct; known fields all={known} units/known={units/known:.2f}; "
              f"candidates={total} lost={len(lost)} gained={gained} field differences={len(changed)}")
        for item in lost: print("    lost", item)
        for item in changed: print("    diff", item)
        summary[name] = {"units": units, "keyed_correct": correct, "keyed_scored": len(scored), "known": known,
                         "candidates": total, "lost": lost, "gained": gained, "changed": changed}
    if len(sys.argv) > 3:
        json.dump({"summary": summary, "runs": results}, open(sys.argv[3], "w"), indent=1,
                  sort_keys=True)

asyncio.run(main())
