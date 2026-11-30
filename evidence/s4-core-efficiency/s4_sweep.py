"""s4_batch's even shares with RESEARCH_MIN_BUDGET set to each given value.
Usage: s4_sweep.py <stage-4 dir> <port> <threshold>..."""
import asyncio, io, contextlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
thresholds = [int(a) for a in sys.argv[3:]]
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], "shares"]
import s4_batch, s4_economy as eco
import research.build as build
async def main():
    for threshold in thresholds:
        build.RESEARCH_MIN_BUDGET = threshold
        print(f"-- research from a share of {threshold}")
        for budget in (240, 300, 330, 360, 390, 420, 450):
            await s4_batch.batch(budget)
asyncio.run(main())
