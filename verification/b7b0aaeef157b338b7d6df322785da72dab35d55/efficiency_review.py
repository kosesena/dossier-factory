"""Frozen A/B/C/D configs, independent eight-field scoring and external mock consumption."""
import asyncio,json,os,sys,time,urllib.request
from pathlib import Path
from lineage_oracle import choose,FIELDS
from temporal_review import canonical
from selection_oracle import timestamp
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parents[1]/'candidate-s4-r3/stage-4/app'))
os.environ.update(NIMBLE_API_KEY='local',NIMBLE_BASE_URL='http://127.0.0.1:19032/nimble')
import research.build as build
expected={e:json.loads((H/f'expected-epoch{e}.json').read_text()) for e in (0,1)}
full=build.reading_order;wording=build.WORDING_QUERIES
def skip(*args):return [(u,c) for u,c in full(*args) if c!=build.NOTHING]
configs={'A':(full,wording),'B':(skip,wording),'C':(full,()),'D':(skip,())}
def admin(path,body=None):
    req=urllib.request.Request('http://127.0.0.1:19032/_mock'+path,data=json.dumps(body).encode() if body is not None else None,headers={'X-Mock-Admin':'local-admin','Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=5) as r:
        data=r.read();return json.loads(data) if data else None
def identity(c):return (c.get('title'),json.dumps(c['value'],sort_keys=True),c['url'],c['origin'])
rows=[];runs={};summary={}
def check(label,ok,actual=None):rows.append(dict(check=label,ok=bool(ok),actual=actual))
async def main():
 for variant,(order,terms) in configs.items():
    build.reading_order,build.WORDING_QUERIES=order,terms
    runs[variant]={};correct=candidates=units=0;slow=0
    for epoch in (0,1):
      for domain,expected_company in expected[epoch]['companies'].items():
        admin('/reset',{'epoch':epoch});spend=[];start=time.monotonic()
        result=await asyncio.wait_for(build.run_build(domain,on_spend=spend.append,cancelled=lambda:False),30)
        elapsed=time.monotonic()-start;calls=admin('/log')['calls'];external=sum(c['cost'] for c in calls)
        check(variant+domain+str(epoch)+' external reservations/cap/time',external==sum(spend)<=80 and elapsed<=10 and result.ok,{'units':external,'seconds':elapsed})
        fields_correct=0;candidate_correct=0
        for field in FIELDS:
            actual=result.fields[field];wanted=expected_company['fields'][field]
            available={identity(c):c for c in wanted['candidates']}
            supported=True
            for c in actual['candidates']:
                source=available.get(identity(c))
                ok=source is not None and all(c[k]==source[k] for k in ('excerpt','kind','true_from')) and timestamp(c['published_at'])==timestamp(source['published_at'])
                check(variant+'/'+str(epoch)+'/'+domain+'/'+field+' independently supported candidate',ok)
                candidate_correct+=int(ok);supported &= ok
            recomputed=choose([{'field':field,**c} for c in actual['candidates']],field);recomputed.pop('corroborated_since',None)
            ranking=canonical(actual)==canonical(recomputed)
            check(variant+'/'+str(epoch)+'/'+domain+'/'+field+' independent selection',ranking)
            fields_correct+=int(supported and ranking and actual['value'] is not None and canonical(actual['value'])==canonical(wanted['value']))
        correct+=fields_correct;candidates+=candidate_correct;units+=external;slow=max(slow,elapsed)
        runs[variant][f'{epoch}/{domain}']={'units':external,'elapsed_seconds':elapsed,'correct_fields':fields_correct,'correct_candidates':candidate_correct,'fields':result.fields,'versions':result.versions,'calls':calls}
    summary[variant]={'units':units,'correct_fields':correct,'correct_candidates':candidates,'units_per_correct_field':units/correct,'slowest_seconds':slow,'metric':'local proxy; all12 companies x2 epochs; independent support and selected value'}
    (H/'efficiency.json').write_text(json.dumps({'candidate_sha':'b7b0aaeef157b338b7d6df322785da72dab35d55','summary':summary,'checks':rows,'runs':runs},indent=2)+'\n')
 for variant in configs:
    losses=[]
    for at,run in runs[variant].items():
        for field in FIELDS:
            before={identity(c) for c in runs['A'][at]['fields'][field]['candidates']}
            after={identity(c) for c in run['fields'][field]['candidates']}
            losses.extend([at,field,list(c)] for c in before-after)
    summary[variant]['candidate_losses_vs_A']=losses
 (H/'efficiency.json').write_text(json.dumps({'candidate_sha':'b7b0aaeef157b338b7d6df322785da72dab35d55','summary':summary,'checks':rows,'runs':runs},indent=2)+'\n')
 print(json.dumps({'summary':summary,'checks':len(rows),'failed':sum(not x['ok'] for x in rows)}))
asyncio.run(main())
