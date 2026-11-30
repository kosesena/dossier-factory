"""Create only named disposable reviewer resources; fails on existing names.

Usage: python repro_setup.py /absolute/clean-clone/stage-3
Needs Docker, dossier-web, s1-verify-r6 and s2-verify-r5 images. No cleanup implicit.
"""
from pathlib import Path
import subprocess,sys,time,urllib.request
H=Path(__file__).resolve().parent
def run(*args):subprocess.run(['docker',*args],check=True)
def container(name,port,image,*args,alias=None,mount=None,provider=None,command=()):
 options=['run','-d','--name',name,'--network','s3-verify-r2-net']
 if alias:options+=['--network-alias',alias]
 if mount:options+=['-v',mount]
 options+=['-p',port]
 if provider:
  options+=['--cpus','2','--memory','3g','-e','PORT=8081']
  for vendor in ('NIMBLE','TAVILY','KERNEL','BROWSERBASE'):
   options+=['-e',vendor+'_API_KEY=local','-e',vendor+'_BASE_URL=http://'+provider+':8080/'+vendor.lower()]
 run(*options,*args,image,*command)
run('build','-t','s3-verify-r2',sys.argv[1])
run('network','create','s3-verify-r2-net')
container('s3-verify-r2-web','18922:8080','dossier-web','-e','MOCK_ADMIN_TOKEN=local-admin',alias='web',mount=str(H/'temporal-corpus')+':/data/corpus:ro')
sample='/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample'
container('s3-verify-r2-sampleweb','18932:8080','dossier-web','-e','MOCK_ADMIN_TOKEN=local-admin',alias='sampleweb',mount=sample+':/data/corpus:ro')
container('s3-verify-r2-audit','18933:8080','python:3.12-slim',alias='audit',mount=str(H/'audit_proxy.py')+':/audit.py:ro',command=('python','/audit.py','--upstream','http://host.docker.internal:18932'))
for name,port,image,provider in [('svc',18921,'s3-verify-r2','web'),('sample',18931,'s3-verify-r2','audit'),('load',18941,'s3-verify-r2','sampleweb'),('old1',18934,'s1-verify-r6','sampleweb'),('old2',18935,'s2-verify-r5','sampleweb')]:
 container('s3-verify-r2-'+name,str(port)+':8081',image,provider=provider)
container('s3-verify-r2-unanswered-provider','18942:8080','python:3.12-slim',alias='unanswered',mount=str(H/'unanswered_provider.py')+':/provider.py:ro',command=('python','/provider.py'))
container('s3-verify-r2-unanswered','18943:8081','s3-verify-r2',provider='unanswered')
for port in (18921,18931,18941,18934,18935,18943):
 deadline=time.monotonic()+60
 while True:
  try:urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=1).close();break
  except Exception:
   if time.monotonic()>deadline:raise
   time.sleep(.1)
print('Reviewer services healthy; run scripts sequentially. Never run against a retained personal instance.')
