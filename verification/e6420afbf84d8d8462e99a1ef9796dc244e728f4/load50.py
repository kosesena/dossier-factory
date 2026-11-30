"""Finite C09/F3: 50 concurrent distinct builds, nofault and .9s-delay, external spend."""
from concurrent.futures import ThreadPoolExecutor
import json,time
from types import SimpleNamespace
from review import Review

args=SimpleNamespace(service='http://s1-verify-svc-r5:8081',mock='http://web:8080',expected='expected-epoch0.json',out='load50-r5.json',sha='e6420afbf84d8d8462e99a1ef9796dc244e728f4')
r=Review(args)
for delay in (0,.9):
    r.reset()
    if delay:r.fault('delay',delay)
    domains=sorted(r.expected['companies'])+[f'verify-unknown-{i}.test' for i in range(38)]
    def create(domain):
        start=time.monotonic()
        status,body,elapsed=r.request('POST','/dossiers',{'domain':domain},key=domain)
        return domain,start,status,elapsed
    with ThreadPoolExecutor(max_workers=50) as pool:created=list(pool.map(create,domains))
    starts={d:t for d,t,_,_ in created}
    terminal={};deadline=min(starts.values())+30
    while len(terminal)<50 and time.monotonic()<deadline:
        status,body,_=r.request('GET','/dossiers?limit=200')
        if status!=200:raise RuntimeError(body)
        now=time.monotonic()
        for d in body['dossiers']:
            if d['state']!='building' and d['domain'] not in terminal:terminal[d['domain']]=now-starts[d['domain']]
        if len(terminal)<50:time.sleep(.05)
    with ThreadPoolExecutor(max_workers=50) as pool:
        dossiers=list(pool.map(lambda d:r.request('GET','/dossiers/'+d)[1],domains))
    calls=r.calls()
    correct=0;expected=0;fields_lost=[]
    for dossier in dossiers:
        domain=dossier['domain']
        if domain in r.expected['companies']:
            correct+=r.citation_checks(domain,dossier,calls)
            expected+=sum(bool(x) for x in r.expected['companies'][domain].values())
            fields_lost.extend(domain+'/'+f for f,rows in r.expected['companies'][domain].items() if rows and dossier['fields'][f]['value'] is None)
        else:r.record('§4',f'{domain} unknown company has no asserted fields',all(x['value'] is None for x in dossier['fields'].values()))
    metrics={'delay':delay,'completed':len(terminal),'max_build_seconds':max(terminal.values(),default=0),'build_seconds':terminal,'max_post_seconds':max(x[3] for x in created),'post_statuses':[x[2] for x in created],'correct_fields':correct,'expected_fields':expected,'fields_lost':fields_lost,'external_units':sum(c['cost'] for c in calls),'dossier_units':sum(d['spent_units'] for d in dossiers),'max_build_units':max(d['spent_units'] for d in dossiers)}
    r.record('§8/F3',f'50 distinct builds delay{delay} all<=10s',len(terminal)==50 and max(terminal.values())<=10,metrics)
    r.record('§4',f'50 builds delay{delay} complete evidence',correct==expected,{'correct':correct,'expected':expected})
    r.record('§9',f'50 builds delay{delay} aggregate spending reconciles',metrics['external_units']==metrics['dossier_units'] and metrics['max_build_units']<=80,metrics)
    r.artifacts[str(delay)]={'metrics':metrics,'dossiers':dossiers,'calls':calls}
    r.save()
    print(json.dumps(metrics),flush=True)
