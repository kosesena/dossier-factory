"""Sequential finite reviewer commands; timing workloads never overlap each other."""
import json,subprocess,sys,time
from pathlib import Path
H=Path(__file__).resolve().parent
SHA='6f3b582e0c670b840b55a1cff2bb2183f99bf5de'
VENV=H.parents[2]/'checks/core/venv/bin/python'
# The dependency environment belongs to this run, not the product under test.
VENV=Path('/Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/core/venv/bin/python')
def py(name,*args):return ['python3',str(H/name),*map(str,args)]
def temporal(port,mock,expected,out):return py('standing_review.py','--service',f'http://127.0.0.1:{port}','--mock',f'http://127.0.0.1:{mock}','--expected',H/expected,'--out',H/out,'--sha',SHA)
def sample(epoch):return py('sample_review.py','--service','http://127.0.0.1:19031','--mock','http://127.0.0.1:19032','--audit','http://127.0.0.1:19033','--expected',H/f'expected-epoch{epoch}.json','--out',H/f'sample-epoch{epoch}.json','--sha',SHA)
groups={
 'origins':[
  ('host-property',py('host_property.py'),90),
  ('controlled',py('controlled_review.py'),90),
  ('standing',temporal(19021,19022,'expected-standing.json','standing.json'),120),
  ('member-fixture',py('member_fixture.py'),30),
  ('members',temporal(19071,19072,'expected-members.json','members.json'),120),
  ('import-matrix',py('import_matrix.py'),90)],
 'batches':[
  ('batch-model',py('batch_model.py'),100),
  ('batch-restart',py('batch_restart.py'),120),
  ('batches',py('batch_review.py','--service','http://127.0.0.1:19031','--mock','http://127.0.0.1:19032','--expected',H/'expected-epoch0.json','--out',H/'batches.json','--sha',SHA),120),
  ('batch-edges',py('batch_edges.py'),120),
  ('batch-concurrency',py('batch_concurrency.py'),120),
  ('idle-cancel',py('idle_cancel.py'),120)],
 'upgrades':[
  ('upgrades',py('upgrade_review.py'),180),
  ('export-controls',py('export_controls.py'),120),
  ('load50',py('load50.py'),180)],
 'sample':[
  ('sample-epoch0',sample(0),120),('sample-epoch1',sample(1),120),
  ('efficiency',[str(VENV),'-B',str(H/'efficiency_review.py')],300)],
 'ui':[
  ('ui-journey',[str(VENV),'-B',str(H/'ui_journey.py')],180),
  ('browser-upgrade',[str(VENV),'-B',str(H/'browser_upgrade.py')],180)]}
group=sys.argv[1];records=[]
for label,cmd,bound in groups[group]:
 start=time.monotonic()
 with (H/(label+'.txt')).open('w') as log:
  result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=bound)
 records.append(dict(label=label,command=cmd,external_timeout=bound,elapsed_seconds=time.monotonic()-start,exit_code=result.returncode))
 (H/('commands-'+group+'.json')).write_text(json.dumps(records,indent=2)+'\n')
 print(json.dumps(records[-1]),flush=True)
 if result.returncode:raise SystemExit(result.returncode)
