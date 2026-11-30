"""Required harness modes, one at a time, exact clean clone."""
import json,subprocess,time
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent;root=H.parents[4];run=H.parents[2]
kickoff=root/'sf-buildathon-2026';python=kickoff/'.venv/bin/python';repo=H.parents[1]/'candidate-s4-r4'
records=[]
for label,flags,out in [('stage4',['--stage','4'],'s4-verify-r4'),('all',['--all'],'s4-verify-all-r4')]:
 cmd=[str(python),'-m','harness','run','--track','dossier','--repo',str(repo),*flags,'--mode','isolated','--out',str(run/'checks'/out)]
 start=datetime.now(timezone.utc).isoformat();t=time.monotonic()
 with (H/('harness-'+label+'.txt')).open('w') as log:p=subprocess.run(cmd,cwd=kickoff,stdout=log,stderr=subprocess.STDOUT,timeout=900)
 records.append(dict(mode=label,command=cmd,started_at=start,ended_at=datetime.now(timezone.utc).isoformat(),seconds=time.monotonic()-t,exit_code=p.returncode))
 (H/'commands-harness.json').write_text(json.dumps(records,indent=2)+'\n')
 print(json.dumps(records[-1]),flush=True)
 if p.returncode:raise SystemExit(p.returncode)
