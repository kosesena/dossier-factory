"""Exact reviewer resource names. Never stops existing containers."""
from pathlib import Path
import subprocess,sys,time,urllib.request,json
H=Path(__file__).resolve().parent
NETWORK='s4-verify-r4-net'
owned=[]
def run(*args):
    return subprocess.run(['docker',*args],check=True,capture_output=True,text=True).stdout.strip()
def launch(name,port,image,provider=None,mount=None,alias=None,command=()):
    name='s4-verify-r4-'+name
    options=['run','-d','--name',name,'--network',NETWORK,'-p',f'{port}:'+('8081' if provider else '8080')]
    if alias:options+=['--network-alias',alias]
    if mount:options+=['-v',mount]
    if image=='dossier-web':options+=['-e','MOCK_ADMIN_TOKEN=local-admin']
    if provider:
        options+=['--cpus','2','--memory','3g','-e','PORT=8081']
        for vendor in ('NIMBLE','TAVILY','KERNEL','BROWSERBASE'):
            options+=['-e',vendor+'_API_KEY=local','-e',vendor+'_BASE_URL=http://'+provider+':8080/'+vendor.lower()]
    cid=run(*options,image,*command)
    owned.append({'name':name,'id':cid,'port':port})
    (H/'owned-resources.json').write_text(json.dumps({'network':NETWORK,'containers':owned},indent=2))
    print(name,flush=True)
def healthy(port,path='/health'):
    deadline=time.monotonic()+60
    while True:
        try:urllib.request.urlopen(f'http://127.0.0.1:{port}'+path,timeout=1).close();return
        except Exception:
            if time.monotonic()>deadline:raise
            time.sleep(.1)
print(run('build','-t','s4-verify-r4',sys.argv[1]),flush=True)
run('network','create',NETWORK)
for name,port,corpus in [('standingweb',19022,H/'standing-corpus'),('lineageweb',19052,H/'lineage-corpus'),('scopeweb',19062,H/'scope-corpus'),('sampleweb',19032,Path('/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample'))]:
    launch(name,port,'dossier-web',mount=str(corpus)+':/data/corpus:ro',alias=name)
    healthy(port,'/_mock/health')
launch('audit',19033,'python:3.12-slim',mount=str(H/'audit_proxy.py')+':/audit.py:ro',alias='audit',command=('python','/audit.py','--upstream','http://sampleweb:8080'))
for name,port,provider in [('standing',19021,'standingweb'),('lineage',19051,'lineageweb'),('scope',19061,'scopeweb'),('sample',19031,'audit'),('load',19041,'sampleweb')]:
    launch(name,port,'s4-verify-r4',provider=provider)
    healthy(port)
print('All reviewer services healthy.',flush=True)
