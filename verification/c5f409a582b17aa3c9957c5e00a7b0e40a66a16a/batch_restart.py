"""S13: actual wire-arrival barrier and durable batch reservations across SIGKILL."""
import json,subprocess,time,urllib.request
from pathlib import Path
from types import SimpleNamespace
from http_base import Review
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:19045',mock='http://127.0.0.1:19022',expected=str(H/'expected-standing.json'),out=str(H/'batch-restart.json'),sha='c5f409a582b17aa3c9957c5e00a7b0e40a66a16a'))
ident=subprocess.check_output(['docker','inspect','--format','{{.Id}}','s4-verify-r1-reserved'],text=True).strip()
def barrier(mode=None):
    req=urllib.request.Request('http://127.0.0.1:19044/_barrier/'+('config' if mode else 'log'),data=json.dumps({'mode':mode}).encode() if mode else None,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=3) as response:return json.load(response)
def restart():
    subprocess.run(['docker','kill','--signal=KILL',ident],check=True,capture_output=True,timeout=10)
    subprocess.run(['docker','start',ident],check=True,capture_output=True,timeout=15)
    began=time.monotonic()
    while time.monotonic()-began<60:
        try:
            if r.request('GET','/health',token=False)[0]==200:break
        except OSError:pass
        time.sleep(.05)
    else:raise TimeoutError('health after kill')
    r.record('S4 Restarts','health <=60s',True,time.monotonic()-began)
    return time.monotonic()
try:
 for budget,mode in ((26,'hold'),(240,'hold'),(240,'429_hold')):
    r.reset();barrier(mode)
    domains=['standing-lab.test','batch-stop-a.test','batch-stop-b.test']
    body={'domains':domains,'budget_units':budget}
    original=r.expect('POST','/batches',202,body,key='kill-batch')
    deadline=time.monotonic()+8;stable=None;since=None
    while time.monotonic()<deadline:
        calls=barrier();pending=[x for x in calls if x['status'] is None and x['cost']]
        if len(pending)>=3:
            signature=len(calls)
            if signature!=stable:stable=signature;since=time.monotonic()
            elif time.monotonic()-since>.2:break
        time.sleep(.02)
    else:raise TimeoutError('provider arrival barrier')
    before=r.request('GET','/batches/'+original['batch_id'])[1]
    started=restart();calls=barrier()
    reserved=sum(c['cost'] for c in calls if c['status'] is None or c['status']<400)
    after=r.expect('GET','/batches/'+original['batch_id'],200)
    dossiers=[r.expect('GET','/dossiers/'+d,200) for d in domains]
    r.record('D4-2','batch and builds terminal within10s after health',after['state']=='done' and all(d['state']=='failed' for d in dossiers) and time.monotonic()-started<=10)
    r.record('D3-7/D4-2','all independently arrived reservations retained',after['spent_units']==before['spent_units']==reserved,{'before':before['spent_units'],'after':after['spent_units'],'wire':reserved})
    r.record('D4-3','batch and per-build caps; costs reconcile',sum(d['spent_units'] for d in dossiers)==reserved<=budget and all(d['spent_units']<=80 for d in dossiers))
    r.record('S4 Restarts','failed first builds unknown',all(all(f['value'] is None for f in d['fields'].values()) for d in dossiers))
    replay=r.expect('POST','/batches',200,body,key='kill-batch');r.record('§7','original batch replay after restart',replay==original)
    valid=r.request('GET','/_test/export',token=False)[1]
    r.expect('POST','/_test/import',204,valid,token=False)
    r.record('§10','interrupted batch roundtrip identical',r.request('GET','/_test/export',token=False)[1]==valid)
    restart()
    r.record('S4 Restarts','second restart no double count',r.request('GET','/batches/'+original['batch_id'])[1]==after)
    if mode=='429_hold':
        gaps=[]
        for c in calls:
            if c['status'] is None:
                previous=[x for x in calls if x['status']==429 and x['path']==c['path'] and x['body']==c['body']]
                if previous:gaps.append(c['started']-previous[0]['answered'])
        r.record('D2-8/D4-3','refund and re-reserve after >=1s',bool(gaps) and min(gaps)>=1,gaps)
    r.artifacts[str(budget)+mode]={'calls':calls,'batch':after,'dossiers':dossiers};r.save()
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
