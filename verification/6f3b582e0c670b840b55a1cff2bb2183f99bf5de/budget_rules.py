"""S11/D4-7 simulated call boundary using candidate Batch and Gateway, no network."""
import argparse,asyncio,json,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('--out',default='budget-rules.json');a=p.parse_args();sys.path.insert(0,a.stage)
from app.state import Batch
from app.research import providers
providers._loop_routers=lambda:None # no SDK/network: only pure gateway accounting is exercised
rows=[]
def check(name,ok,actual=None):rows.append(dict(check=name,ok=bool(ok),actual=actual))
class Refused(providers.ProviderError):
    def __init__(self,*args):
        super().__init__(*args)
        self.status_code=500;self.retryable=False
async def run():
    for cap in (1,2,3,24,25,26,79,80,81):
        batch=Batch('b','u',cap,());sent=[];trace=[]
        def spend(n):batch.spent_units+=n;trace.append(batch.spent_units)
        gates=[providers.Gateway(spend,lambda:False,batch.admits) for _ in range(50)]
        async def call(i):
            async def send():sent.append(i);return object()
            return await gates[i]._paid_call(3,attempt=send)
        await asyncio.gather(*(call(i) for i in range(50)))
        expected=min(50,cap//3)*3
        check('flood cap '+str(cap),batch.spent_units==len(sent)*3==expected and max(trace,default=0)<=cap,{'spent':batch.spent_units,'sends':len(sent),'expected':expected})
        async def should_stop():sent.append('late');return object()
        await gates[-1]._paid_call(1,attempt=should_stop)
        await gates[-1]._call(0,attempt=should_stop)
        check('closure blocks cheaper/free '+str(cap),'late' not in sent)
    batch=Batch('refund','u',25,());released=asyncio.Event();arrived=asyncio.Event();sent=[]
    def spend(n):batch.spent_units+=n
    g=providers.Gateway(spend,lambda:False,batch.admits);other=providers.Gateway(spend,lambda:False,batch.admits)
    async def refused():arrived.set();await released.wait();raise Refused('nimble','controlled500')
    pending=asyncio.create_task(g._paid_call(25,attempt=refused));await arrived.wait()
    async def unwanted():sent.append(True);return object()
    await other._paid_call(1,attempt=unwanted);released.set();await pending
    check('refusal releases units',batch.spent_units==0,batch.spent_units)
    await other._paid_call(1,attempt=unwanted);await g._call(0,attempt=unwanted)
    check('refund cannot reopen closed batch',batch.closed and not sent,{'closed':batch.closed,'sent':sent})
    batch=Batch('local','u',200,())
    def spend(n):batch.spent_units+=n
    g=providers.Gateway(spend,lambda:False,batch.admits);other=providers.Gateway(spend,lambda:False,batch.admits)
    async def yes():return True
    await g._paid_call(80,attempt=yes)
    await g._paid_call(1,attempt=yes)
    ok=await other._paid_call(1,attempt=yes)
    check('per-build cap leaves other build open',ok is True and batch.spent_units==81 and not batch.closed)
asyncio.run(run())
Path(a.out).write_text(json.dumps({'candidate_sha':'6f3b582e0c670b840b55a1cff2bb2183f99bf5de','kind':'simulated call boundary; no HTTP or durable storage claim','checks':rows},indent=2)+'\n')
print(json.dumps({'checks':len(rows),'failed':[x for x in rows if not x['ok']]}))
