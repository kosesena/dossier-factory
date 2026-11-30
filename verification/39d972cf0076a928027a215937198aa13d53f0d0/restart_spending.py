"""Actual idle/in-flight restart and externally confirmed pre-kill spending."""
import json
from pathlib import Path
import subprocess
import time
from types import SimpleNamespace
from http_base import Review,FIXTURE
from restart_review import idle_restart,observable

ROOT=Path(__file__).resolve().parent
args=SimpleNamespace(service='http://127.0.0.1:18921',mock='http://127.0.0.1:18922',
                     expected=str(ROOT/'expected-temporal.json'))
r=Review(args);domain='timeline-lab.test'
container='s3-verify-r2-svc'
ident=subprocess.check_output(['/usr/local/bin/docker','inspect','--format','{{.Id}}',container],text=True).strip()
artifacts={}

def restart():
    subprocess.run(['/usr/local/bin/docker','kill','--signal=KILL',ident],check=True,capture_output=True,timeout=10)
    began=time.monotonic()
    subprocess.run(['/usr/local/bin/docker','start',ident],check=True,capture_output=True,timeout=15)
    while time.monotonic()-began<60:
        try:
            if r.request('GET','/health',token=False)[:2]==(200,{'status':'ok'}):return time.monotonic()-began
        except OSError:pass
        time.sleep(.1)
    raise TimeoutError('restart health')

try:
    r.token=r.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)['token']
    artifacts['idle']=idle_restart(r,container,domain,
        ['2026-03-01T09:00:00Z','2026-03-02T09:00:00Z','2026-03-08T09:00:00Z'],
        ['2025-01-01','2025-02-01','2025-04-01'])
    for mode in ('first','refresh'):
        r.reset()
        baseline=0;committed=None
        if mode=='refresh':
            r.expect('POST','/dossiers',202,{'domain':domain},key='baseline')
            committed=r.terminal(domain,timeout=30)
            baseline=committed['spent_units']
        for provider in ('nimble','tavily'):
            r.expect('POST','/_mock/faults',204,{'provider':provider,'methods':['extract'],'mode':'delay','seconds':8},admin=True,token=False)
        before=len(r.calls())
        response=r.expect('POST',f'/dossiers/{domain}/refresh' if mode=='refresh' else '/dossiers',202,
                          None if mode=='refresh' else {'domain':domain},key='kill-key')
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            current=r.request('GET',f'/dossiers/{domain}')[1]
            calls=r.calls()[before:]
            confirmed=sum(c['cost'] for c in calls)
            if current['state']=='building' and current['spent_units']>=baseline+25 and confirmed>=25:break
            time.sleep(.03)
        assert current['state']=='building' and confirmed>=25,'No charged in-flight positive control'
        r.record('§8/9','pre-kill confirmed provider spending '+mode,current['spent_units']>=baseline+confirmed,
                 {'stored':current['spent_units'],'baseline':baseline,'confirmed':confirmed})
        health=restart()
        restored=r.expect('GET',f'/dossiers/{domain}',200)
        r.record('S3 Restarts/D3-4','postkill completed state '+mode,restored['state']==('ready' if committed else 'failed'))
        if committed:r.record('S3 Restarts/D3-4','postkill committed fields '+mode,restored['fields']==committed['fields'])
        else:r.record('S3 Restarts/D3-4','postkill first unknown '+mode,all(f['value'] is None for f in restored['fields'].values()))
        r.record('§8 spent_units / S3 Restarts','postkill retains confirmed units '+mode,
                 restored['spent_units']>=baseline+confirmed,
                 {'before':current['spent_units'],'after':restored['spent_units'],'confirmed_minimum':baseline+confirmed})
        replay=r.expect('POST',f'/dossiers/{domain}/refresh' if mode=='refresh' else '/dossiers',200,
                         None if mode=='refresh' else {'domain':domain},key='kill-key')
        r.record('§7/S3 Restarts','postkill original replay '+mode,replay==response)
        artifacts[mode]={'prekill':current,'confirmed_calls':calls,'confirmed_units':confirmed,'baseline':baseline,
                         'restored':restored,'healthy_seconds':health}
        # Let old mock threads finish before resetting its log for the next case.
        time.sleep(8.2)
finally:
    (ROOT/'restart-spending.json').write_text(json.dumps({'candidate_sha':'39d972cf0076a928027a215937198aa13d53f0d0','checks':r.rows,'artifacts':artifacts},indent=2)+'\n')
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
