"""S12 provider failure outcomes with independent sample field expectations."""
from pathlib import Path
from types import SimpleNamespace
import json,time
from http_base import Review
from temporal_review import canonical
from lineage_oracle import choose
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:19041',mock='http://127.0.0.1:19032',expected=str(H/'expected-epoch0.json'),out=str(H/'failure-matrix.json'),sha='c5f409a582b17aa3c9957c5e00a7b0e40a66a16a'))
domain='halvorsen-robotics.test'
corpus=json.loads(next(Path('/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample').glob('*halvorsen*')).read_text())
searchable={p['url'] for p in corpus['pages'] if 0 in p['epochs'] and p.get('searchable',True)}
cases=[('other500',[('tavily',['search','extract','research'],'error'),('kernel',['session'],'error'),('browserbase',['session','browse'],'error')],'ready'),('other429',[('tavily',['search','extract','research'],'rate_limit')],'ready'),('research500',[(p,['research'],'error') for p in ('nimble','tavily')],'ready'),('all500',[(p,['search','extract','research','session','browse'],'error') for p in ('nimble','tavily','kernel','browserbase')],'failed')]
try:
 for label,faults,state in cases:
    r.reset()
    for provider,methods,mode in faults:r.expect('POST','/_mock/faults',204,{'provider':provider,'methods':methods,'mode':mode},admin=True,token=False)
    start=time.monotonic();r.expect('POST','/dossiers',202,{'domain':domain},key=label);d=r.terminal(domain,30);elapsed=time.monotonic()-start
    calls=r.calls();units=sum(c['cost'] for c in calls)
    r.record('S4 Provider failure',label+' correct terminal within10s',d['state']==state and elapsed<=10,{'state':d['state'],'seconds':elapsed})
    r.record('§9',label+' refused free and spend reconciled',all(c['cost']==0 for c in calls if c['status']>=400) and d['spent_units']==units<=80,units)
    if state=='ready':
        for name,wanted in r.expected['companies'][domain]['fields'].items():
            if label=='research500':wanted=choose([{'field':name,**c} for c in wanted['candidates'] if c['url'] in searchable],name)
            r.record('S4 Provider failure',label+' supported selected '+name,canonical(d['fields'][name]['value'])==canonical(wanted['value']),d['fields'][name]['value'],wanted['value'])
    else:r.record('S4 Provider failure','all failed zero spend unknown',units==0 and all(f['value'] is None for f in d['fields'].values()))
    r.artifacts[label]={'dossier':d,'calls':calls,'elapsed':elapsed};r.save()
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
