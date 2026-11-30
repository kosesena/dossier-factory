"""Bounded independent simulated provider flood; candidate code stays unchanged."""
import asyncio,itertools,json,sys,time
from types import SimpleNamespace as S
sys.path.insert(0,sys.argv[1]+'/app')
from research import providers as p
from research.build import run_build

async def main():
    external=[];serial=itertools.count()
    class Job:
        async def aresult(self,**kw):return S(structured={},citations=[])
    class Router:
        async def submit_research(self,*a,**kw):external.append(25);await asyncio.sleep(.01);return Job()
        async def search(self,*a,**kw):
            external.append(1);n=next(serial);await asyncio.sleep(.01)
            return S(results=[S(url=f'https://budget-lab.test/{n}/{i}',content='Budget Lab CEO: Dana Ruiz.') for i in range(10)])
        async def extract(self,*a,**kw):
            external.append(3);await asyncio.sleep(.01)
            return S(documents=[S(content='Domain: budget-lab.test\nKind: own\n\nBudget Lab CEO: Dana Ruiz.')])
    router=Router();p._router=lambda:router;p._loop_routers=lambda:itertools.repeat(router)
    charged=[];started=time.monotonic()
    out=await asyncio.wait_for(run_build('budget-lab.test',on_spend=charged.append,cancelled=lambda:False),5)
    actual={'seconds':time.monotonic()-started,'external':sum(external),'charged':sum(charged),'renders':external.count(3),'candidates':len(out.fields['ceo']['candidates']),'ready':out.ok}
    actual['pass']=actual['external']==actual['charged']==80 and actual['renders']==actual['candidates']==15 and out.ok
    print(json.dumps(actual));return 0 if actual['pass'] else 1
raise SystemExit(asyncio.run(main()))
