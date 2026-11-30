"""Finite independent engine probes against the exact image; simulated provider behavior.

No network or live provider calls. Candidate source is unchanged. --mutate replaces
one guard on an in-memory disposable module instance for check sensitivity only.
"""
import argparse
import asyncio
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0,'/srv')
from app.research import providers
from app.research.build import run_build
from app.research.support import supported_value
from oracle_checks import CASES

def provider_error(status):
    error=providers.ProviderError('nimble',f'simulated HTTP {status}')
    error.status_code=status
    error.retryable=status>=500
    error.retry_after=None
    return error

async def checks(mutate=None):
    rows=[]
    def row(name,expected,actual):
        rows.append({'check':name,'expected':expected,'actual':actual,'ok':expected==actual})
    for clause,field,text,expected in CASES:
        row(clause+': '+text,expected,supported_value(text,'acme-robotics.test',field))
    spent=[]
    providers._router=lambda: None
    gateway=providers.Gateway(spent.append,lambda:False)
    if mutate=='budget':
        # Disposable process only: remove the before-call budget condition.
        gateway._may_start=lambda units,late: True
    starts=[]
    async def answer():
        starts.append(1)
        await asyncio.sleep(.001)
        return 'ok'
    await asyncio.gather(*(gateway._call(1,attempt=answer) for _ in range(81)))
    row('§9 concurrent 81 one-unit calls stop exactly at 80',80,sum(spent))
    row('§9 no over-budget request started',80,len(starts))
    for used,cost,expected in [(78,1,79),(79,1,80),(80,1,80),(54,25,79),(55,25,80),(56,25,56)]:
        g=providers.Gateway(lambda n:None,lambda:False)
        g.spent=used
        await g._call(cost,attempt=answer)
        row(f'§9 boundary initial={used} call={cost}',expected,g.spent)
    g=providers.Gateway(lambda n:None,lambda:False)
    async def lost(): raise ConnectionError('simulated unanswered')
    await g._call(25,attempt=lost)
    row('§9 connection failure full cost',25,g.spent)
    g=providers.Gateway(lambda n:None,lambda:False)
    async def refused(): raise provider_error(400)
    await g._call(25,attempt=refused)
    row('§9 refusal cost zero',0,g.spent)
    # Cancellation while a dependency never finishes; external bound two seconds.
    cancel=False
    g=providers.Gateway(lambda n:None,lambda:cancel)
    async def never(): await asyncio.Event().wait()
    task=asyncio.create_task(g._call(1,attempt=never))
    await asyncio.sleep(.05)
    cancel=True
    await asyncio.wait_for(task,2)
    row('G3 cancellation returns without next call',False,g._may_start(1,False))
    # A.1–A.5 risky-rule sensitivity: only in this disposable process.
    if mutate=='support':
        import app.research.support as support
        support.NEGATIONS=()
        row('§1.1 deliberate negation fault detected',None,support.supported_value('Acme Robotics reportedly raised $12M.','acme-robotics.test','funding_total'))
    else:
        row('§1.1 negation rejected',None,supported_value('Acme Robotics reportedly raised $12M.','acme-robotics.test','funding_total'))
    return rows

async def slow_errors():
    # Every provider answer arrives in 0.95 s, satisfying the §8 <=1 s premise.
    class Router:
        async def search(self,*args,**kw): return await self.error()
        async def extract(self,*args,**kw): return await self.error()
        async def submit_research(self,*args,**kw): return await self.error()
        async def error(self):
            await asyncio.sleep(.95)
            raise provider_error(500)
    providers._router=lambda:Router()
    loop=asyncio.get_running_loop()
    started=loop.time()
    spent=[]
    result=await asyncio.wait_for(run_build('quillmate.test',on_spend=spent.append,cancelled=lambda:False),20)
    elapsed=loop.time()-started
    return {'check':'§8 each error answer <=1s; entire build <=10s','elapsed_seconds':elapsed,'ok':elapsed<=10,'build_ok':result.ok,'charged_units':sum(spent),'simulation':True}

async def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mutate',choices=['budget','support'])
    parser.add_argument('--slow-errors',action='store_true')
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    result=[await slow_errors()] if args.slow_errors else await checks(args.mutate)
    Path(args.out).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'checks':len(result),'failures':[r for r in result if not r['ok']]},indent=2))
    return all(r['ok'] for r in result)

if __name__=='__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
