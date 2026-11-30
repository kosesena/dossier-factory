"""Reproduce §8 fast-answer timeout via unchanged service and real WebRouter."""
import json
from pathlib import Path
import time
import urllib.request
from types import SimpleNamespace
from review import Review,FIXTURE

args=SimpleNamespace(service='http://s1-verify-slow-svc-r2:8081',mock='http://s1-verify-fault-r2:8080',expected='expected-epoch0.json',out='slow-http-r2.json',sha='0b7f3e665f7ba2bca630f4ee041d6d751f3b7d95')
r=Review(args)
deadline=time.monotonic()+60
while True:
    try:
        if r.request('GET','/health',token=False)[0]==200:break
    except Exception:
        if time.monotonic()>deadline:raise
        time.sleep(.1)
r.expect('POST','/_test/reset',204,FIXTURE,token=False)
r.token=r.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)['token']
started=time.monotonic()
r.expect('POST','/dossiers',202,{'domain':'quillmate.test'},key='slow')
result=r.terminal('quillmate.test',timeout=20)
elapsed=time.monotonic()-started
calls=json.load(urllib.request.urlopen(args.mock+'/log',timeout=5))['calls']
r.record('§8','every actual provider answer <=1s',all(c['elapsed_seconds']<=1 for c in calls),max(c['elapsed_seconds'] for c in calls))
r.record('§8','actual service build terminal within 10s',elapsed<=10,elapsed,10)
r.record('§8/§9','all-provider-errors failed zero spend',result['state']=='failed' and result['spent_units']==0)
r.artifacts={'provider_calls':calls,'elapsed_seconds':elapsed,'dossier':result}
r.save()
print(json.dumps({'elapsed_seconds':elapsed,'max_provider_seconds':max(c['elapsed_seconds'] for c in calls),'calls':len(calls),'state':result['state']},indent=2))
