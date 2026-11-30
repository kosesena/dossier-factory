"""S13 idle temporal/batch durability, then cancellation during repeated batch refusals."""
import json,subprocess,time,urllib.request
from pathlib import Path
from types import SimpleNamespace
from http_base import Review,FIXTURE
from restart_review import idle_restart
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:19071',mock='http://127.0.0.1:19072',expected=str(H/'expected-members.json'),out=str(H/'idle-cancel.json'),sha='6f3b582e0c670b840b55a1cff2bb2183f99bf5de'))
owned='s4-verify-r4-holdback';ident=subprocess.check_output(['docker','inspect','--format','{{.Id}}',owned],text=True).strip()
try:
 r.token=r.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)['token']
 body={'domains':['member-lab.test'],'budget_units':1};original=r.expect('POST','/batches',202,body,key='idle-existing')
 batch=r.expect('GET','/batches/'+original['batch_id'],200);before=r.request('GET','/_test/export',token=False)[1]
 r.artifacts['idle']=idle_restart(r,owned,'member-lab.test',['2026-03-01T09:00:00Z','2026-03-04T09:00:00Z','2026-03-07T09:00:00Z'],['2024-01-01','2025-01-01','2027-01-01'])
 r.record('S4 Restarts','idle whole committed export identical',r.request('GET','/_test/export',token=False)[1]==before)
 r.record('S4 Restarts','idle batch identical',r.request('GET','/batches/'+original['batch_id'])[1]==batch)
 r.record('§7','idle original batch replay',r.expect('POST','/batches',200,body,key='idle-existing')==original)
 r.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)
 r.expect('POST','/_test/clock',422,{'now':'2026-03-01T00:00:00Z'},token=False,code='validation_failed')
 for action in ('reset','import'):
    r.reset();clean=r.request('GET','/_test/export',token=False)[1];r.fault('rate_limit')
    r.expect('POST','/batches',202,{'domains':['cancel-a.test','cancel-b.test','cancel-c.test'],'budget_units':240},key='cancel-'+action)
    deadline=time.monotonic()+3
    while len(r.calls())<10 and time.monotonic()<deadline:time.sleep(.02)
    r.record('S4 Cancellation','first refusal wave observed '+action,len(r.calls())>=10)
    r.expect('POST','/_test/'+action,204,FIXTURE if action=='reset' else clean,token=False)
    time.sleep(.4);count=len(r.calls());time.sleep(2.1)
    r.record('S4 Cancellation','no retries after replacement '+action,len(r.calls())==count)
    current=r.request('GET','/_test/export',token=False)[1]
    r.record('S4 Cancellation','no stale batches/dossiers '+action,current['state']['batches']==[] and current['state']['dossiers']==[])
    subprocess.run(['docker','kill',ident],capture_output=True,check=True,timeout=10);subprocess.run(['docker','start',ident],capture_output=True,check=True,timeout=15)
    start=time.monotonic()
    while time.monotonic()-start<60:
        try:
            if r.request('GET','/health',token=False)[0]==200:break
        except OSError:pass
        time.sleep(.05)
    r.record('S4 Cancellation','replacement survives restart '+action,r.request('GET','/_test/export',token=False)[1]==current)
    r.record('§9','refused waves free '+action,sum(c['cost'] for c in r.calls())==0)
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
