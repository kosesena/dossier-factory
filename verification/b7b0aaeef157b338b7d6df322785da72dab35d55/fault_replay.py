"""Repeat passing controls then disposable one-rule faults. Candidate stays read-only."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
stage=Path(sys.argv[1]).resolve();records=[]
def execute(source,driver,out):
 command=['docker','run','--rm','--network','none','-v',str(H)+':/review','-v',str(source)+':/candidate:ro','-w','/review','s4-verify-r3','python','-B',driver,'/candidate','/review/'+out+'.json']
 p=subprocess.run(command,capture_output=True,text=True,timeout=30)
 (H/(out+'.txt')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 data=json.loads((H/(out+'.json')).read_text());failures=sum(not x['ok'] for x in data['checks'])
 records.append(dict(command=command,checks=len(data['checks']),failures=failures))
 return failures
cases=[('malformed_rules.py','malformed-rules','malformed-fault','app/research/build.py','return bool(url_host(url)) and urlsplit(url).scheme in ("http", "https")','return True # disposable: read every URL'),
 ('recording_control.py','recording-control','recording-fault','app/history.py','return {key: candidate[key] for key in keys}','from app.research.lineage import url_host\n    return {key: (url_host(candidate["url"]) if key == "origin" else candidate[key]) for key in keys}')]
for driver,control,fault,path,old,new in cases:
 assert execute(stage,driver,control)==0
 with tempfile.TemporaryDirectory(prefix='s4-r3-fault-') as temp:
  copied=Path(temp)/'stage-4';shutil.copytree(stage,copied)
  file=copied/path;text=file.read_text();assert text.count(old)==1;file.write_text(text.replace(old,new))
  assert execute(copied,driver,fault)>0
(H/'fault-replay.json').write_text(json.dumps({'candidate_sha':'b7b0aaeef157b338b7d6df322785da72dab35d55','runs':records,'temporary_sources_removed':True,'candidate_unchanged':True},indent=2)+'\n')
print(json.dumps(records))
