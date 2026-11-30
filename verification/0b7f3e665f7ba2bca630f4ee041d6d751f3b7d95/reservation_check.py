"""Changed research-reservation guard: actual and one-fault disposable process."""
import argparse,asyncio,json,sys
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,'/srv')
from app.research import providers

async def main():
    parser=argparse.ArgumentParser();parser.add_argument('--fault',action='store_true');args=parser.parse_args()
    starts=[];charged=[]
    class Router:
        async def submit_research(self,*a,**kw):
            starts.append(25);await asyncio.sleep(.01)
            class Job:
                async def aresult(self,**kw):return NS(structured={},citations=[])
            return Job()
    providers._router=lambda:Router()
    g=providers.Gateway(charged.append,lambda:False)
    if args.fault:g._may_start=lambda *a,**kw:True
    async def one():starts.append(1);await asyncio.sleep(.01);return 'ok'
    await asyncio.wait_for(asyncio.gather(*(g._call(1,attempt=one) for _ in range(100)),g.research('evidence-lab.test')),5)
    result={'fault_removed_preflight':args.fault,'external_attempt_units':sum(starts),'charged_units':sum(charged),'gateway_spent':g.spent,'reservation_after':g._reserved,'expected_units':80,'passes':sum(starts)==sum(charged)==g.spent==80 and g._reserved==0,'simulation':True}
    Path('reservation-fault-r2.json' if args.fault else 'reservation-r2.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
asyncio.run(main())
