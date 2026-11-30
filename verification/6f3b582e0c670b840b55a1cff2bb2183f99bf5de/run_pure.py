"""Bounded sequential pure/supplied checks and changed-rule fault sensitivity."""
import json,subprocess,tempfile,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;stage=H.parents[1]/'candidate-s4-r4/stage-4';records=[]
def run(label,args,bound=30):
 cmd=['docker','run','--rm','--network','none','--name','s4-verify-r4-pure','-v',str(H)+':/review','-v',str(stage)+':/candidate:ro','-w','/review','s4-verify-r4',*args]
 with (H/(label+'.txt')).open('w') as log:
  try:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=bound)
  except subprocess.TimeoutExpired:
   subprocess.run(['docker','rm','-f','s4-verify-r4-pure'],capture_output=True);raise
 records.append(dict(label=label,command=cmd,bound_seconds=bound,exit_code=p.returncode));assert p.returncode==0,label
 (H/'commands-pure.json').write_text(json.dumps(records,indent=2)+'\n')
run('emittability',['python','-B','emittability_review.py','/candidate','/review/emittability.json'])
assert all(x['ok'] for x in json.loads((H/'emittability.json').read_text())['checks'])
original=stage
with tempfile.TemporaryDirectory(prefix='s4-r4-emittability-fault-') as t:
 stage=Path(t)/'stage-4';shutil.copytree(original,stage)
 p=stage/'app/research/lineage.py';s=p.read_text();old='return bool(origin) and url_host(url) == origin';assert s.count(old)==1
 p.write_text(s.replace(old,'return bool(origin) and url_host(url) == origin.lower() # disposable permissive case fault'))
 run('emittability-fault',['python','-B','emittability_review.py','/candidate','/review/emittability-fault.json'])
 assert any(not x['ok'] for x in json.loads((H/'emittability-fault.json').read_text())['checks'])
stage=original
run('malformed-rules',['python','-B','malformed_rules.py','/candidate','/review/malformed-rules.json'])
run('pure-rules',['python','-B','pure_rules.py','/candidate','--out','/review/pure-rules.json'])
run('supplied-units',['sh','-c','cd /candidate && python -B -m unittest discover -s tests'],120)
source=H.parents[2]/'checks/core/s4_regress_emittable.py';shutil.copy2(source,H/source.name)
run('supplied-emittability',['python','-B',source.name,'/candidate'],60)
print(json.dumps(records))
