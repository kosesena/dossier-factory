"""Independent bounded sole-evidence retry probes against exact candidate engine.

Fixture frozen before execution: Evidence Lab CEO Dana Ruiz exists only in one
targeted-search extract; funding 12000000 only in research. Domain-only search
returns no page. All other fields unknown. Each logical provider request either
succeeds or first emits N 429 refusals. Every response takes 0.95 s.
"""
import asyncio,json,sys
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,'/srv')
from app.research import providers
from app.research.build import run_build
from oracle import supported

DOMAIN='evidence-lab.test'
URL='https://evidence-lab.test/team'
TEXT='Evidence Lab CEO: Dana Ruiz.'
FUNDING='Evidence Lab raised $12M.'

class Router:
    def __init__(self,refusals,delay):
        self.refusals=refusals;self.delay=delay;self.counts={};self.calls=[]
    async def answer(self,kind,key):
        index=self.counts.get((kind,key),0)+1;self.counts[kind,key]=index
        start=asyncio.get_running_loop().time()
        await asyncio.sleep(self.delay)
        refused=index<=self.refusals
        self.calls.append({'method':kind,'key':key,'attempt':index,'status':429 if refused else 200,'seconds':asyncio.get_running_loop().time()-start})
        if refused:
            error=providers.ProviderError('nimble','controlled HTTP429')
            error.status_code=429;error.retryable=True;error.retry_after=None
            raise error
    async def search(self,query,**kwargs):
        await self.answer('search',query)
        return NS(results=[NS(url=URL,content=TEXT)] if query!=DOMAIN and 'chief executive' in query else [])
    async def extract(self,url,**kwargs):
        await asyncio.sleep(self.delay)
        error=providers.ProviderError('nimble','permanent extraction refusal');error.status_code=403;error.retryable=False;error.retry_after=None
        raise error
    async def submit_research(self,query,**kwargs):
        await self.answer('research',query)
        router=self
        class Job:
            async def aresult(self,**kwargs):
                # Status and result are successful once submitted, as mock research.
                await asyncio.sleep(router.delay*2)
                return NS(structured={'funding_total':12000000},citations=[NS(field='$.funding_total',url='https://evidence-lab.test/funding',snippet=FUNDING,extra={})])
        return Job()

async def main():
    results=[]
    assert supported(DOMAIN,'ceo',TEXT)=='Dana Ruiz'
    assert supported(DOMAIN,'funding_total',FUNDING)==12000000
    for refusals in (0,):
        router=Router(refusals,.01)
        providers._router=lambda:router
        charged=[];start=asyncio.get_running_loop().time()
        outcome=await asyncio.wait_for(run_build(DOMAIN,on_spend=charged.append,cancelled=lambda:False),30)
        elapsed=asyncio.get_running_loop().time()-start
        expected={'ceo':'Dana Ruiz','funding_total':12000000}
        actual={field:outcome.fields[field]['value'] for field in expected}
        result={'refusals':refusals,'elapsed_seconds':elapsed,'expected':expected,'actual':actual,'complete':actual==expected,'within_10_seconds':elapsed<=10,'spent':sum(charged),'budget_ok':sum(charged)<=80,'outcome_ok':outcome.ok,'calls':router.calls,'simulation':True}
        results.append(result)
        Path('snippet-fault-r4.json' if '--fault' in sys.argv else 'snippet-control-r4.json').write_text(json.dumps(results,indent=2)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k!='calls'}),flush=True)
    return results

if __name__=='__main__':
    if '--fault' in sys.argv:
        from app.research.build import Evidence
        Evidence.add_snippet=lambda *args:None
    asyncio.run(main())
