"""Add only exact owned review containers to the existing resource ledger."""
from pathlib import Path
import json,subprocess,time,urllib.request
H=Path(__file__).resolve().parent
ledger=json.loads((H/'owned-resources.json').read_text())
def launch(name,port,image,provider=None,mount=None,alias=None,command=()):
    name='s4-verify-r4-'+name
    args=['docker','run','-d','--name',name,'--network',ledger['network'],'-p',f'{port}:'+('8081' if provider else '8080')]
    if mount:args+=['-v',mount]
    if image=='dossier-web':args+=['-e','MOCK_ADMIN_TOKEN=local-admin']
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

launch('hostweb',19082,'dossier-web',mount=str(H/'host-corpus')+':/data/corpus:ro',alias='hostweb')
launch('hosts',19081,'s4-verify-r4',provider='hostweb')
launch('hostold3',19083,'s3-verify-r3',provider='hostweb')
