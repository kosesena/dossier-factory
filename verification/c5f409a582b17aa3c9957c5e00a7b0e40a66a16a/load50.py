"""S16 actual constrained HTTP builds and batches; direct mock, independent ranking."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import json,time
from http_base import Review
from lineage_oracle import FIELDS,choose,Standing
from temporal_review import canonical
from support_oracle import collapse,prose
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:19041',mock='http://127.0.0.1:19032',expected=str(H/'expected-epoch0.json'),out=str(H/'load50.json'),sha='c5f409a582b17aa3c9957c5e00a7b0e40a66a16a'))
try:
 for mode in ('individual','batch'):
  for delay in (0,.9):
    r.reset()
    if delay:r.fault('delay',delay)
    domains=sorted(r.expected['companies'])+[f's4-load-{i}.test' for i in range(38)]
    def create(d):
        start=time.monotonic();status,body,elapsed=r.request('POST','/dossiers',{'domain':d},key=d)
        return d,start,status,elapsed
    if mode=='individual':
        with ThreadPoolExecutor(max_workers=50) as pool:created=list(pool.map(create,domains))
        starts={d:t for d,t,_,_ in created};batch=None
    else:
        start=time.monotonic();status,body,elapsed=r.request('POST','/batches',{'domains':domains,'budget_units':4000},key='load-batch')
        created=[(d,start,status,elapsed) for d in domains];starts={d:start for d in domains};batch=body
    terminal={};deadline=min(starts.values())+30
    while len(terminal)<50 and time.monotonic()<deadline:
        _,body,_=r.request('GET','/dossiers?limit=200');now=time.monotonic()
        for d in body['dossiers']:
            if d['state']!='building' and d['domain'] not in terminal:terminal[d['domain']]=now-starts[d['domain']]
        if len(terminal)<50:time.sleep(.04)
    with ThreadPoolExecutor(max_workers=50) as pool:dossiers=list(pool.map(lambda d:r.request('GET','/dossiers/'+d)[1],domains))
    calls=r.calls();correct=candidates=0
    for dossier in dossiers:
        domain=dossier['domain']
        r.record('§8',domain+' ready',dossier['state']=='ready')
        if domain not in r.expected['companies']:
            r.record('A.2',domain+' unknown',all(f['value'] is None for f in dossier['fields'].values()));continue
        for field in FIELDS:
            actual=dossier['fields'][field];wanted=r.expected['companies'][domain]['fields'][field]
            model=Standing().add(field,choose([{'field':field,**c} for c in actual['candidates']],field),dossier['researched_at'])
            model['learned_at']=dossier['researched_at'] if model['value'] is not None else None
            supported=all(any(c['value']==w['value'] and c.get('title')==w.get('title') and c['url']==w['url'] and collapse(c['excerpt'])==w['excerpt'] for w in wanted['candidates']) for c in actual['candidates'])
            served=all(any(call['method']=='extract' and call['cost']==3 and any(s['url']==c['url'] and collapse(c['excerpt']) in collapse(prose(s['text'])) for s in call['served']) for call in calls) for c in actual['candidates'])
            ok=supported and served and canonical(model)==canonical(actual)
            r.record('S4 evidence/ranking',domain+'/'+field+' supported and independently ranked',ok)
            correct+=int(ok and actual['value'] is not None and canonical(actual['value'])==canonical(wanted['value']));candidates+=len(actual['candidates']) if ok else 0
    metrics={'mode':mode,'delay':delay,'completed':len(terminal),'max_build_seconds':max(terminal.values(),default=0),'build_seconds':terminal,'correct_fields':correct,'correct_candidates':candidates,'external_units':sum(c['cost'] for c in calls),'stored_units':sum(d['spent_units'] for d in dossiers),'max_units':max(d['spent_units'] for d in dossiers),'max_POST':max(x[3] for x in created)}
    r.record('§8/G5','50 builds<=10s',len(terminal)==50 and max(terminal.values())<=10,metrics)
    r.record('§2','POSTs202<=5s',all(x[2]==202 and x[3]<5 for x in created))
    r.record('§9','aggregate spending reconciled',metrics['external_units']==metrics['stored_units'] and metrics['max_units']<=80,metrics)
    if batch:
        final=r.request('GET','/batches/'+batch['batch_id'])[1]
        r.record('S4 batch budget','batch done within cap and externally reconciled',final['state']=='done' and final['spent_units']==metrics['external_units']<=4000,final)
    r.artifacts[mode+str(delay)]={'metrics':metrics,'dossiers':dossiers,'calls':calls};r.save()
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
