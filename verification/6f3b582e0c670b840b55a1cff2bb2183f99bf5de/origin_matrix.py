"""S15 D4-13 bounded independently declared shape table, real HTTP valid control."""
from types import SimpleNamespace
from pathlib import Path
from copy import deepcopy
import json
from http_base import Review
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:19061',mock='http://127.0.0.1:19062',expected=str(H/'expected-scope.json'),out=str(H/'origin-matrix.json'),sha='6f3b582e0c670b840b55a1cff2bb2183f99bf5de'))
def replace(x,origin):
 if isinstance(x,dict):
  for k,v in x.items():
   if k=='origin':x[k]=origin
   elif k=='origins':x[k]=[origin] if v else []
   else:replace(v,origin)
 elif isinstance(x,list):
  for v in x:replace(v,origin)
try:
 r.reset();r.build('origin-scope-lab.test','shape-control');valid=r.request('GET','/_test/export',token=False)[1]
 r.expect('POST','/_test/import',204,valid,token=False)
 r.record('§10','valid exact roundtrip',r.request('GET','/_test/export',token=False)[1]==valid)
 cases=json.loads((H/'origin-shape-expectations.json').read_text())['cases']
 cases.sort(key=lambda c: 0 if c['origin']=='2001:db8::1' else 1 if c['origin']=='2001:DB8::1' else 2)
 for case in cases:
  r.expect('POST','/_test/import',204,valid,token=False)
  altered=deepcopy(valid);replace(altered,case['origin'])
  status,body,_=r.request('POST','/_test/import',altered,token=False)
  label=repr(case['origin'])
  r.record('D4-13','origin shape '+label,status==case['expected_status'] and (status==204 or body.get('error',{}).get('code')=='validation_failed'),{'status':status,'body':body},case['expected_status'])
  current=r.request('GET','/_test/export',token=False)[1]
  r.record('§10','shape atomic/roundtrip '+label,current==(altered if case['expected_status']==204 else valid))
 r.expect('POST','/_test/import',204,valid,token=False)
finally:r.save()
