"""T01/T02 actual HTTP controls; simple hand-specified expected values and dates."""
from pathlib import Path
from types import SimpleNamespace
import json,time
from http_base import Review
H=Path(__file__).parent
r=Review(SimpleNamespace(service='http://127.0.0.1:18921',mock='http://127.0.0.1:18922',expected=str(H/'expected-epoch0.json'),out=str(H/'boundary.json'),sha='b6aafe5476ff7286f4f553bdd503f63143dcb491'))
try:
 for epoch,c in enumerate(json.loads((H/'expected-boundary.json').read_text())):
  r.reset();r.expect('POST','/_mock/epoch',204,{'epoch':epoch},admin=True,token=False)
  started=time.monotonic();_,d,_=r.build('boundary-lab.test');f=d['fields'];calls=r.calls()
  r.record('A.1/S3 Executives',c['name']+' CEO',f['ceo']['value']==c.get('ceo'),f['ceo']['value'],c.get('ceo'))
  actual=[(x['title'],x['value']) for x in f['executives']['candidates']]
  r.record('S3 Executives',c['name']+' candidates',actual==[tuple(x) for x in c.get('exec',[])],actual,c.get('exec',[]))
  r.record('S3 Two times',c['name']+' dates',all(x['true_from']==c['date'] for field in f.values() for x in field['candidates']))
  r.record('§9',c['name']+' external spend',d['spent_units']==sum(x['cost'] for x in calls)<=80)
  r.record('§8',c['name']+' prompt build<=10',time.monotonic()-started<=10)
  r.record('S3 Executives',c['name']+' research six fields',all(set(x['fields'])==set(f)-{'executives'} for x in calls if x['method']=='research'))
  r.artifacts[c['name']]={'dossier':d,'calls':calls}
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
