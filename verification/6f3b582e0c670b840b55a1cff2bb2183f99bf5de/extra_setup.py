"""Add only exact owned review containers to the existing resource ledger."""
from pathlib import Path
import json,subprocess,time,urllib.request
H=Path(__file__).resolve().parent
ledger=json.loads((H/'owned-resources.json').read_text())
def launch(name,port,image,provider=None,mount=None,alias=None,command=()):
    name='s4-verify-r4-'+name
    args=['docker','run','-d','--name',name,'--network',ledger['network'],'-p',f'{port}:'+('8081' if provider else '8080')]
    if mount:args+=['-v',mount]
    if alias:args+=['--network-alias',alias]
    if provider:
        args+=['--cpus','2','--memory','3g','-e','PORT=8081']
        for vendor in ('NIMBLE','TAVILY','KERNEL','BROWSERBASE'):
            args+=['-e',vendor+'_API_KEY=local','-e',vendor+'_BASE_URL=http://'+provider+':8080/'+vendor.lower()]
    cid=subprocess.check_output([*args,image,*command],text=True).strip()
    ledger['containers'].append(dict(name=name,id=cid,port=port))
    (H/'owned-resources.json').write_text(json.dumps(ledger,indent=2)+'\n')
    if provider:
        end=time.monotonic()+60
        while time.monotonic()<end:
            try:urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=1).close();break
            except OSError:time.sleep(.1)
        else:raise TimeoutError(name)
    print(name,flush=True)
source=(H.parents[1]/'s3/r2/reservation_provider.py').read_text()
(H/'reservation_provider.py').write_text(source.replace('http://web:8080','http://standingweb:8080'))
launch('barrier',19044,'python:3.12-slim',mount=str(H/'reservation_provider.py')+':/barrier.py:ro',alias='barrier',command=('python','/barrier.py'))
launch('reserved',19045,'s4-verify-r4',provider='barrier')
for name,port,image in [('old1',19034,'s1-verify-r6'),('old2',19035,'s2-verify-r5'),('old3',19036,'s3-verify-r3')]:
    launch(name,port,image,provider='sampleweb')
