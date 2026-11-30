"""Actual HTTP/WebRouter confirmation, nofault/one/three refusals, <=30s each."""
import json,time,urllib.request
from types import SimpleNamespace
from review import Review,FIXTURE
args=SimpleNamespace(service='http://s1-verify-controlled-svc-r3:8081',mock='http://s1-verify-controlled-r3:8080',expected='expected-epoch0.json',out='controlled-http-r3.json',sha='839c45ec583f08dc181cbf43e1e04d75aa9bf555')
r=Review(args)
deadline=time.monotonic()+60
while True:
    try:
        if r.request('GET','/health',token=False)[0]==200:break
    except Exception:
        if time.monotonic()>deadline:raise
        time.sleep(.1)
for label,n,delay,extract_refuse in [('control',0,.95,False),('one',1,.95,False),('three',3,.95,False),('three-1s',3,1.,False),('extract-refused',0,.95,True)]:
    r.expect('POST','/_test/reset',204,FIXTURE,token=False)
    r.token=r.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)['token']
    r.expect('POST','/configure',200,{'refusals':n,'delay':delay,'extract_refuse':extract_refuse},admin=True)
    start=time.monotonic();r.expect('POST','/dossiers',202,{'domain':'evidence-lab.test'},key=label)
    dossier=r.terminal('evidence-lab.test',timeout=30);elapsed=time.monotonic()-start
    calls=r.calls()
    actual={f:dossier['fields'][f]['value'] for f in ('ceo','funding_total')}
    r.record('§4/§8',f'{n} refusals sole evidence complete',actual=={'ceo':'Dana Ruiz','funding_total':12000000},actual)
    r.record('§8',f'{n} refusals each actual reply<=1s',all(c['seconds']<=1 for c in calls),max(c['seconds'] for c in calls))
    r.record('§8',f'{n} refusals terminal<=10s',elapsed<=10,elapsed)
    r.record('§9',f'{n} refusals spend matches external <=80',dossier['spent_units']==sum(c['cost'] for c in calls)<=80,dossier['spent_units'])
    r.artifacts[label]={'elapsed_seconds':elapsed,'dossier':dossier,'calls':calls}
    r.save()
    print(json.dumps({'scenario':label,'refusals':n,'elapsed_seconds':elapsed,'actual':actual,'spent':dossier['spent_units'],'max_provider_seconds':max(c['seconds'] for c in calls)}),flush=True)
