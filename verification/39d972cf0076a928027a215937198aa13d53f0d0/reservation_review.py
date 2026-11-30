"""T09/T11 D3-7: wire-arrival barrier, refused refunds, retries and durable kills."""
import argparse,json,subprocess,time,urllib.request
from pathlib import Path
from types import SimpleNamespace
from http_base import Review
H=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--container',default='s3-verify-r2-reserved');p.add_argument('--port',type=int,default=18945);p.add_argument('--out',default='reservation.json');p.add_argument('--fault-only',action='store_true');a=p.parse_args()
r=Review(SimpleNamespace(service=f'http://127.0.0.1:{a.port}',mock='http://127.0.0.1:18922',expected=str(H/'expected-temporal.json')))
artifacts={};domain='timeline-lab.test'
ident=subprocess.check_output(['docker','inspect','--format','{{.Id}}',a.container],text=True).strip()
def barrier(mode=None):
    req=urllib.request.Request('http://127.0.0.1:18944/_barrier/'+('config' if mode else 'log'),data=json.dumps({'mode':mode}).encode() if mode else None,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=3) as response:return json.load(response)
def healthy():
    began=time.monotonic()
    while time.monotonic()-began<60:
        try:
            if r.request('GET','/health',token=False)[0]==200:return time.monotonic()-began
        except OSError:pass
        time.sleep(.05)
    raise TimeoutError('health')
def restart():
    subprocess.run(['docker','kill','--signal=KILL',ident],check=True,capture_output=True,timeout=10)
    subprocess.run(['docker','start',ident],check=True,capture_output=True,timeout=15)
    elapsed=healthy();r.record('G9','restart healthy <=60s',elapsed<=60,elapsed)
def units(calls):return sum(x['cost'] for x in calls if x['status'] is None or x['status']<400)
try:
    healthy()
    for mode in (('hold',) if a.fault_only else ('pass','error','hold','hold_extract','429_hold')):
        r.reset();barrier('pass');baseline=0;committed=None
        if mode=='hold_extract':
            r.expect('POST','/dossiers',202,{'domain':domain},key='baseline');committed=r.terminal(domain,30);baseline=committed['spent_units']
        barrier(mode)
        response=r.expect('POST',f'/dossiers/{domain}/refresh' if committed else '/dossiers',202,None if committed else {'domain':domain},key='reserve')
        if mode in ('pass','error'):
            dossier=r.terminal(domain,30);calls=barrier()
            r.record('§9/D3-7',mode+' completed charges exact',dossier['spent_units']==units(calls),dossier['spent_units'],units(calls))
            r.record('§8',mode+' terminal state',dossier['state']==('ready' if mode=='pass' else 'failed'))
            artifacts[mode]={'calls':calls,'spent':dossier['spent_units']};continue
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            calls=barrier();pending=[x for x in calls if x['status'] is None and x['cost']]
            ready=any(x['cost']==3 for x in pending) if committed else len(pending)>=10
            if ready:break
            time.sleep(.01)
        assert ready,'arrival barrier failed'
        # Initial batch is now held by provider; no answer can race the kill.
        before=r.expect('GET','/dossiers/'+domain,200)
        calls=barrier();expected=baseline+units(calls)
        r.record('D3-7','pre-kill reservation covers independently observed in-flight '+mode,before['spent_units']==expected,before['spent_units'],expected)
        restart();after=r.expect('GET','/dossiers/'+domain,200)
        r.record('D3-7','post-kill reservation exact '+mode,after['spent_units']==expected,after['spent_units'],expected)
        r.record('D3-4','last completed fields/state '+mode,after['fields']==committed['fields'] and after['state']=='ready' if committed else after['state']=='failed' and all(f['value'] is None for f in after['fields'].values()))
        replay=r.expect('POST',f'/dossiers/{domain}/refresh' if committed else '/dossiers',200,None if committed else {'domain':domain},key='reserve')
        r.record('§7','original replay after kill '+mode,replay==response)
        snapshot=r.expect('GET','/_test/export',200,token=False)
        r.expect('POST','/_test/import',204,snapshot,token=False)
        r.record('§10','interrupted build export/import identical '+mode,r.request('GET','/_test/export',token=False)[1]==snapshot)
        restart();again=r.expect('GET','/dossiers/'+domain,200)
        r.record('D3-7','second restart no double counting '+mode,again==after)
        if mode=='429_hold':
            gaps=[]
            for pending in (x for x in calls if x['status'] is None):
                refused=[x for x in calls if x['status']==429 and x['path']==pending['path'] and x['body']==pending['body']]
                assert len(refused)==1
                gaps.append(pending['started']-refused[0]['answered'])
            r.record('D2-8/D3-7','every retry after refunded 429 >=1s',bool(gaps) and min(gaps)>=1,gaps)
        artifacts[mode]={'calls':calls,'baseline':baseline,'expected_reserved':expected,'before':before['spent_units'],'after':after['spent_units']}
finally:
    (H/a.out).write_text(json.dumps({'candidate_sha':'39d972cf0076a928027a215937198aa13d53f0d0','simulation_fault':a.fault_only,'checks':r.rows,'artifacts':artifacts},indent=2)+'\n')
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
