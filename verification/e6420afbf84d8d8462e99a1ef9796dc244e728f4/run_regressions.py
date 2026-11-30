"""Host orchestration: sequential actual-service regressions; local mocks only."""
import subprocess
from pathlib import Path
R=Path('/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r5')
D='/usr/local/bin/docker';C='/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample'
def docker(*args):
    return subprocess.run([D,*args],check=True,capture_output=True,text=True).stdout
print(docker('run','-d','--name','s1-verify-web-r5','--network','s1-verify-r5','--network-alias','web','-e','MOCK_ADMIN_TOKEN=local-admin','-v',C+':/data/corpus:ro','df-dossier-mockweb'),flush=True)
print(docker('run','-d','--name','s1-verify-fault-r5','--network','s1-verify-r5','--user','0','-v',str(R)+':/review:ro','--entrypoint','python','s1-verify-r5','/review/fault_server.py'),flush=True)
for name,host in [('svc','web'),('slow-svc','s1-verify-fault-r5')]:
    print(docker('run','-d','--name',f's1-verify-{name}-r5','--network','s1-verify-r5','--cpus','2','--memory','3g','-e','PORT=8081','-e','NIMBLE_API_KEY=local','-e',f'NIMBLE_BASE_URL=http://{host}:8080/nimble','s1-verify-r5'),flush=True)
for name,args in [('slow_http',['slow_http.py']),('load50',['load50.py']),('sample',['review.py','--service','http://s1-verify-svc-r5:8081','--mock','http://web:8080','--expected','expected-epoch0.json','--out','sample-r5.json','--sha','e6420afbf84d8d8462e99a1ef9796dc244e728f4','--sections','corpus'])]:
    p=subprocess.run([D,'run','--rm','--network','s1-verify-r5','--user','0','-v',str(R)+':/review','-w','/review','--entrypoint','python','s1-verify-r5',*args],capture_output=True,text=True,timeout=180)
    (R/(name+'-stdout.txt')).write_text(p.stdout+p.stderr)
    print(name,'exit',p.returncode,flush=True)
    if p.returncode:raise SystemExit(p.returncode)
