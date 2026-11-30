"""Serialized sample regression on the exact candidate, local mock only."""
import subprocess
from pathlib import Path
R=Path('/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r6')
D='/usr/local/bin/docker'; C='/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample'
def docker(*args):
    return subprocess.run([D,*args],check=True,capture_output=True,text=True).stdout
print(docker('run','-d','--name','s1-verify-web-r6','--network','s1-verify-r6','--network-alias','web','-e','MOCK_ADMIN_TOKEN=local-admin','-v',C+':/data/corpus:ro','df-dossier-mockweb'),flush=True)
print(docker('run','-d','--name','s1-verify-svc-r6','--network','s1-verify-r6','--cpus','2','--memory','3g','-e','PORT=8081','-e','NIMBLE_API_KEY=local','-e','NIMBLE_BASE_URL=http://web:8080/nimble','s1-verify-r6'),flush=True)
docker('run','--rm','--network','s1-verify-r6','--user','0','-v',str(R)+':/review:ro','--entrypoint','python','s1-verify-r6','/review/wait_health.py')
p=subprocess.run([D,'run','--rm','--network','s1-verify-r6','--user','0','-v',str(R)+':/review','-w','/review','--entrypoint','python','s1-verify-r6','review.py','--service','http://s1-verify-svc-r6:8081','--mock','http://web:8080','--expected','expected-epoch0.json','--out','sample-r6.json','--sha','a20e6fafc265b91862675e2b3ca908c47de09d6e','--sections','corpus'],capture_output=True,text=True,timeout=180)
(R/'sample-output.txt').write_text(p.stdout+p.stderr)
print('sample exit',p.returncode,flush=True)
raise SystemExit(p.returncode)
