"""Single T08 malformed-field probe following valid real export/import control."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from http_base import Review
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:18946',mock='http://127.0.0.1:18922',expected=str(H/'expected-temporal.json')))
try:
    r.reset();r.expect('POST','/dossiers',202,{'domain':'timeline-lab.test'},key='valid');r.terminal('timeline-lab.test',30)
    good=r.expect('GET','/_test/export',200,token=False)
    r.expect('POST','/_test/import',204,good,token=False)
    r.record('§10','valid model roundtrip',r.request('GET','/_test/export',token=False)[1]==good)
    bad=deepcopy(good)
    c=next(c for v in bad['state']['dossiers'][0]['builds'][0]['versions'] for c in v['candidates'] if c['field']=='ceo')
    c['field']='bogus'
    status,body,_=r.request('POST','/_test/import',bad,token=False)
    r.record('§10/S3 Candidates','unknown candidate field rejected422',status==422 and body.get('error',{}).get('code')=='validation_failed',{'status':status,'body':body})
    r.record('§10','invalid field import atomic',r.request('GET','/_test/export',token=False)[1]==good)
    r.expect('POST','/_test/import',204,good,token=False)
finally:
    (H/'import-fault.json').write_text(json.dumps({'candidate_sha':'cce3ea89048dfc1decbca778963264681407000e','checks':r.rows,'mode':'disposable semantic acceptance fault, not candidate'},indent=2)+'\n')
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
