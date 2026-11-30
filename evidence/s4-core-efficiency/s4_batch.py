"""Batches over the six keyed companies (epoch 0) against one shared budget that stops all
calls at the first it cannot pay: units spent and correct known fields.
`latched` gives every build the whole 80; `shares` gives each its even share as `budget`.
Usage: s4_batch.py <stage-4 dir> [port] latched|shares"""
import asyncio, inspect, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
mode = sys.argv.pop()
import s4_economy as eco
KEY = json.load(open(eco.S + "/key.json"))
DOMAINS = [d for d in KEY if "expected" in KEY[d]]

async def batch(budget):
    eco.admin("/reset", {"epoch": 0}); state = {"left": budget, "stopped": False}
    def may(units):
        if state["stopped"] or units > state["left"]:
            state["stopped"] = True; return False
        state["left"] -= units; return True
    def refund(units):
        if units < 0: state["left"] -= units
    async def one(index, domain):
        extra = {}
        if mode == "shares":
            extra["budget"] = min(80, budget // len(DOMAINS) + (index < budget % len(DOMAINS)))
        return await eco.run_build(domain, on_spend=refund, cancelled=lambda: False, may_spend=may, **extra)
    outs = await asyncio.gather(*(one(i, d) for i, d in enumerate(DOMAINS)))
    spent = sum(c["cost"] for c in eco.admin("/log")["calls"])
    assert spent <= budget and spent == budget - state["left"], (spent, budget, state)
    correct = sum(o.fields[n]["value"] is not None and eco.right(n, o.fields[n]["value"], KEY[d]["expected"]["4"]["0"].get(n))
                  for d, o in zip(DOMAINS, outs) for n in eco.FIELDS)
    wrong = sum(o.fields[n]["value"] is not None and not eco.right(n, o.fields[n]["value"], KEY[d]["expected"]["4"]["0"].get(n))
                for d, o in zip(DOMAINS, outs) for n in eco.FIELDS)
    findable = sum(KEY[d]["expected"]["4"]["0"].get(n) not in (None, {"list": []}) for d in DOMAINS for n in eco.FIELDS)
    print(f"{mode} budget={budget:4d} spent={spent:4d} builds ok={sum(o.ok for o in outs)}/6 correct known fields={correct} of {findable} with an expected value "
          f"known but not the expected={wrong} units/correct={spent / correct if correct else float('inf'):.2f}")

async def main():
    for budget in (0, 1, 25, 60, 120, 180, 240, 300, 360, 420, 480, 600):
        await batch(budget)
if __name__ == "__main__":
    asyncio.run(main())
