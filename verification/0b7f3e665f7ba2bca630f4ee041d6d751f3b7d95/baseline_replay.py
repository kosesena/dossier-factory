"""Replay pinned A/B/C/D algorithms on clean ea05cec; score independently."""
import asyncio,hashlib,json,sys,time
from pathlib import Path
from types import SimpleNamespace
from review import Review

pinned=Path('/pinned/experiment.py').read_text()
assert hashlib.sha256(pinned.encode()).hexdigest()=='30cdb3d8ca8732b5d66cec9dfe2e68beac72e5049d7ea5b7d1be0f317d4a5578'
source=pinned.replace('BASE = "http://127.0.0.1:18711"','BASE = "http://s1-verify-baseline-web-r2:8080"').replace('asyncio.run(main())','')
sys.argv=['experiment.py','/baseline/stage-1']
namespace={'__name__':'pinned_experiment'}
exec(compile(source,'pinned-experiment.py','exec'),namespace)
args=SimpleNamespace(expected='expected-epoch0.json',out='baseline-score-r2.json',sha='ea05cecadd789f4ecf75979cc29e4849f62b4063')
r=Review(args)
def record(clause,label,ok,actual=None,expected=None):
    row={'clause':clause,'check':label,'ok':bool(ok)}
    if not ok:row.update(actual=actual,expected=expected)
    r.rows.append(row)
r.record=record

async def main():
    results={}
    for label,function in [('A','fast_search'),('B','all_queries'),('C','run_build'),('D','no_research')]:
        rows=[]
        for domain in sorted(r.expected['companies']):
            namespace['admin']('/reset',{'epoch':0})
            charged=[];started=time.monotonic()
            out=await asyncio.wait_for(namespace[function](domain,on_spend=charged.append,cancelled=lambda:False),30)
            elapsed=time.monotonic()-started
            calls=namespace['admin']('/log')['calls']
            correct=r.citation_checks(domain,{'fields':out.fields},calls)
            units=sum(c['cost'] for c in calls)
            priced=r.cost_checks(domain,{'spent_units':sum(charged)},calls)
            rows.append({'domain':domain,'units':units,'independent_units':priced,'correct_fields':correct,'expected_fields':sum(bool(x) for x in r.expected['companies'][domain].values()),'elapsed_seconds':elapsed,'fields':out.fields})
        results[label]={'units':sum(x['units'] for x in rows),'correct_fields':sum(x['correct_fields'] for x in rows),'expected_fields':69,'elapsed_seconds':sum(x['elapsed_seconds'] for x in rows),'rows':rows}
        print(label,json.dumps({k:v for k,v in results[label].items() if k!='rows'}),flush=True)
        r.artifacts={'pinned_source_sha256':hashlib.sha256(pinned.encode()).hexdigest(),'source_revision':args.sha,'variants':results,'metric':'local proxy units per independently correct field; D expected to lose fields'}
        r.save()
asyncio.run(main())
