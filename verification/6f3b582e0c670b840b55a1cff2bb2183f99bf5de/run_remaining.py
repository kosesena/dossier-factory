"""Finite affected HTTP/import/economy/UI checks, serialized, bounded."""
import subprocess,json,time
from pathlib import Path
H=Path(__file__).resolve().parent
P=H.parents[2]/'checks/core/venv/bin/python'
jobs=[('batch-model',['python3','-B',str(H/'batch_model.py')],120),
 ('upgrades',['python3','-B',str(H/'upgrade_review.py')],180),
 ('export-controls',['python3','-B',str(H/'export_controls.py')],120),
 ('sample',['python3','-B',str(H/'run_regressions.py'),'sample'],360),
 ('ui',['python3','-B',str(H/'run_regressions.py'),'ui'],360)]
records=[]
for label,cmd,bound in jobs:
 start=time.monotonic()
 with (H/(label+'-run.txt')).open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=bound)
 records.append(dict(label=label,command=cmd,bound=bound,seconds=time.monotonic()-start,exit_code=p.returncode))
 (H/'commands-remaining.json').write_text(json.dumps(records,indent=2)+'\n')
 print(json.dumps(records[-1]),flush=True)
 if p.returncode:raise SystemExit(p.returncode)
