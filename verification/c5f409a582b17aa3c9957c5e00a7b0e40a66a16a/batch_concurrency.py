"""S10–12/S16 actual overlapping batches, external aggregate and exactly-once refresh."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import json,time
from batch_review import BatchReview
from lineage_oracle import FIELDS,classify
from temporal_review import canonical
H=Path(__file__).resolve().parent
r=BatchReview(SimpleNamespace(service='http://127.0.0.1:19041',mock='http://127.0.0.1:19032',expected=str(H/'expected-epoch0.json'),out=str(H/'batch-concurrency.json'),sha='c5f409a582b17aa3c9957c5e00a7b0e40a66a16a'))
try:
 for mode in ('none','delay','error','rate_limit'):
    r.reset();r.expect('POST','/dossiers',202,{'domain':'preexisting.test'},key='existing');existing=r.terminal('preexisting.test',30)
    r.expect('POST','/_mock/reset',204,{'epoch':0},admin=True,token=False)
    if mode=='delay':r.fault(mode,.9)
    elif mode!='none':r.fault(mode)
    bodies=[{'domains':['preexisting.test']+[f'overlap-{(i+j)%12}.test' for j in range(6)],'budget_units':budget} for i,budget in enumerate((25,80,26,81,79,24,120,200))]
    start=time.monotonic()
    with ThreadPoolExecutor(max_workers=8) as pool:responses=list(pool.map(lambda i:r.request('POST','/batches',bodies[i],key='batch-'+str(i)),range(8)))
    r.record('§2','eight overlapping batch responses202<=5s '+mode,all(s==202 and t<5 for s,b,t in responses))
    ids=[b['batch_id'] for s,b,t in responses];end=start+30;batches=[]
    while time.monotonic()<end:
        batches=[r.request('GET','/batches/'+i)[1] for i in ids]
        r.record('S4 shared budgets','all observed caps '+mode,all(0<=b['spent_units']<=b['budget_units'] for b in batches))
        if all(b['state']=='done' for b in batches):break
        time.sleep(.05)
    else:raise TimeoutError('overlap batches30s')
    listed=r.request('GET','/dossiers?limit=200')[1]['dossiers']
    dossiers=[r.request('GET','/dossiers/'+d['domain'])[1] for d in listed]
    calls=r.calls();units=sum(c['cost'] for c in calls)
    r.record('S4 batch accounting','batch sums external '+mode,sum(b['spent_units'] for b in batches)==units,{'batches':sum(b['spent_units'] for b in batches),'wire':units})
    r.record('S4 batch accounting','dossier deltas external '+mode,sum(d['spent_units'] for d in dossiers)-existing['spent_units']==units)
    r.record('S4 overlap','exactly13 unique dossiers '+mode,len(dossiers)==13 and len({d['domain'] for d in dossiers})==13)
    r.record('§9','all per-build caps and refusals free '+mode,all(d['spent_units']<=80 for d in dossiers) and all(c['cost']==0 for c in calls if c['status']>=400))
    for domain in {d for b in bodies for d in b['domains']} - {'preexisting.test'}:
        r.record('S4 overlap','at most one successful exact search '+mode+domain,sum(c['query']==domain and c['method']=='search' and c['status']==200 for c in calls)<=1)
    r.artifacts[mode]={'batches':batches,'dossiers':dossiers,'calls':calls,'elapsed_seconds':time.monotonic()-start};r.save()
 r.reset();domain='corvid-security.test';r.expect('POST','/dossiers',202,{'domain':domain},key='first');before=r.terminal(domain,30)
 r.expect('POST','/_mock/reset',204,{'epoch':1},admin=True,token=False);r.fault('delay',.9)
 r.expect('POST','/_test/clock',204,{'now':'2026-03-02T09:00:00Z'},token=False)
 paths=['/changes?limit=200',f'/dossiers/{domain}/history','/dossiers?limit=200']
 def work(i):return r.request('POST',f'/dossiers/{domain}/refresh',key='mixed-'+str(i)) if i<20 else r.request('GET',paths[i%3])
 with ThreadPoolExecutor(max_workers=50) as pool:responses=list(pool.map(work,range(50)))
 after=r.terminal(domain,30);feed=r.request('GET','/changes?limit=200')[1];expected=[]
 for f in FIELDS:
    kind=classify(f,before['fields'][f],after['fields'][f])
    if kind:expected.append(dict(seq=len(expected)+1,domain=domain,field=f,type=kind,**{'from':before['fields'][f]['value'],'to':after['fields'][f]['value']},true_from=after['fields'][f]['true_from'],learned_at='2026-03-02T09:00:00Z'))
 r.record('§2/G10','50 mixed requests <=5s',all(s==(202 if i<20 else 200) and t<5 for i,(s,b,t) in enumerate(responses)))
 r.record('G10','one refresh build',sum(c['method']=='search' and c['query']==domain and c['status']==200 for c in r.calls())==1)
 r.record('G10','eight-field feed exactly once/order',canonical(feed)==canonical({'changes':expected,'has_more':False}),feed,expected)
 r.artifacts['mixed']={'before':before,'after':after,'feed':feed,'calls':r.calls()}
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
