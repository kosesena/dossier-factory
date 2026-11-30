"""Actual HTTP load on a direct mock connection; no audit listener bottleneck."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import json,time
from http_base import Review
from temporal_oracle import FIELDS,choose,classify
from temporal_review import canonical
from support_oracle import collapse,prose
ROOT=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:18941',mock='http://127.0.0.1:18932',expected=str(ROOT/'expected-epoch0.json'),out=str(ROOT/'load50.json'),sha='39d972cf0076a928027a215937198aa13d53f0d0'))
try:
 for delay in (0,.9):
    r.reset()
    if delay:r.fault('delay',delay)
    domains=sorted(r.expected['companies'])+[f's3-unknown-{i}.test' for i in range(38)]
    def create(domain):
        start=time.monotonic();status,body,elapsed=r.request('POST','/dossiers',{'domain':domain},key=domain)
        return domain,start,status,elapsed
    with ThreadPoolExecutor(max_workers=50) as pool:created=list(pool.map(create,domains))
    starts={d:t for d,t,_,_ in created};terminal={};deadline=min(starts.values())+30
    while len(terminal)<50 and time.monotonic()<deadline:
        _,body,_=r.request('GET','/dossiers?limit=200');now=time.monotonic()
        for d in body['dossiers']:
            if d['state']!='building' and d['domain'] not in terminal:terminal[d['domain']]=now-starts[d['domain']]
        if len(terminal)<50:time.sleep(.04)
    with ThreadPoolExecutor(max_workers=50) as pool:dossiers=list(pool.map(lambda d:r.request('GET','/dossiers/'+d)[1],domains))
    calls=r.calls();correct=candidates=0
    for dossier in dossiers:
        domain=dossier['domain']
        if domain not in r.expected['companies']:
            r.record('A.2',domain+' unknown',all(f['value'] is None for f in dossier['fields'].values()));continue
        for field in FIELDS:
            actual=dossier['fields'][field];expected=r.expected['companies'][domain]['fields'][field]
            fixed=json.loads(json.dumps(expected))
            fixed['learned_at']=dossier['researched_at'] if fixed['value'] is not None else None
            for c in fixed['candidates']:c.update(retrieved_at=dossier['researched_at'],learned_at=dossier['researched_at'])
            ok=canonical(actual)==canonical(fixed)
            served=all(any(call['method']=='extract' and call['cost']==3 and any(s['url']==c['url'] and collapse(c['excerpt']) in collapse(prose(s['text'])) for s in call['served']) for call in calls) for c in actual['candidates'])
            r.record('S3 candidates/selection',domain+'/'+field+' complete and browser proven',ok and served)
            correct+=int(ok and served and actual['value'] is not None);candidates+=len(actual['candidates']) if ok and served else 0
    metrics={'delay':delay,'completed':len(terminal),'max_build_seconds':max(terminal.values(),default=0),'build_seconds':terminal,
             'correct_fields':correct,'correct_candidates':candidates,'external_units':sum(c['cost'] for c in calls),
             'stored_units':sum(d['spent_units'] for d in dossiers),'max_units':max(d['spent_units'] for d in dossiers),'max_POST':max(x[3] for x in created)}
    r.record('§8/G5','50 builds<=10s '+str(delay),len(terminal)==50 and max(terminal.values())<=10,metrics)
    r.record('§2','50 POSTs202<=5s '+str(delay),all(x[2]==202 and x[3]<5 for x in created))
    r.record('§9','50 spending reconciled '+str(delay),metrics['external_units']==metrics['stored_units'] and metrics['max_units']<=80,metrics)
    r.record('S3 completeness','50 full sample '+str(delay),correct==81 and candidates==129)
    r.artifacts[str(delay)]={'metrics':metrics,'dossiers':dossiers,'calls':calls};r.save()
 # Existing ready dossiers: simultaneous refreshes coalesce, feed exactly once.
 domain='corvid-security.test';before=r.request('GET','/dossiers/'+domain)[1]
 r.expect('POST','/_mock/epoch',204,{'epoch':1},admin=True,token=False)
 r.expect('POST','/_test/clock',204,{'now':'2026-03-02T09:00:00Z'},token=False)
 start_calls=len(r.calls())
 with ThreadPoolExecutor(max_workers=20) as pool:
    responses=list(pool.map(lambda i:r.request('POST',f'/dossiers/{domain}/refresh',key='concurrent-'+str(i)),range(20)))
 after=r.terminal(domain,30);feed=r.request('GET','/changes?limit=200')[1]
 expected=[]
 for field in FIELDS:
    kind=classify(field,before['fields'][field],after['fields'][field])
    if kind:expected.append(dict(seq=len(expected)+1,domain=domain,field=field,type=kind,**{'from':before['fields'][field]['value'],'to':after['fields'][field]['value']},true_from=after['fields'][field]['true_from'],learned_at='2026-03-02T09:00:00Z'))
 r.record('S3 Concurrency/G10','20 refreshes202',all(s==202 for s,_,_ in responses))
 r.record('S3 Concurrency/G10','20 refreshes one search/build',sum(c['method']=='search' and c['query']==domain and c['status']==200 for c in r.calls()[start_calls:])==1)
 r.record('S3 Concurrency/G10','20 refreshes feed exactly once/order',canonical(feed)==canonical({'changes':expected,'has_more':False}),feed,expected)
 r.artifacts['concurrent_feed']={'before':before,'after':after,'feed':feed}
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
