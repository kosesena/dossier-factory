"""S15: origin is a normalized domain. Whole-model consistent invalid-domain probe."""
from types import SimpleNamespace
from pathlib import Path
from copy import deepcopy
import json
from http_base import Review
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:19061',mock='http://127.0.0.1:19062',expected=str(H/'expected-scope.json'),sha='6f3b582e0c670b840b55a1cff2bb2183f99bf5de'))
r.reset();r.build('origin-scope-lab.test','origin-import')
valid=r.request('GET','/_test/export',token=False)[1]
r.expect('POST','/_test/import',204,valid,token=False)
r.record('§10','valid roundtrip identical',r.request('GET','/_test/export',token=False)[1]==valid)
def corrupt(value):
    if isinstance(value,dict):
        for key,entry in value.items():
            if key=='origin':value[key]='not/a/domain'
            elif key=='origins':value[key]=['not/a/domain'] if entry else []
            else:corrupt(entry)
    elif isinstance(value,list):
        for entry in value:corrupt(entry)
bad=deepcopy(valid);corrupt(bad)
# Scope epoch0 has exactly one evidence candidate and one origin. All derived origin
# locations are updated consistently; value/rank/date/history/spend remain unchanged.
source=valid['state']['dossiers'][0]['builds'][0]
r.record('repro control','one candidate source',sum(len(p['candidates']) for p in source['versions'])==1)
status,response,_=r.request('POST','/_test/import',bad,token=False)
r.record('§10/S4 Origins','invalid origin rejected422',status==422 and response.get('error',{}).get('code')=='validation_failed',{'status':status,'response':response})
r.record('§10','invalid origin atomic',r.request('GET','/_test/export',token=False)[1]==valid)
public=r.request('GET','/dossiers/origin-scope-lab.test')[1]
r.expect('POST','/_test/import',204,valid,token=False)
(H/'import-origin.json').write_text(json.dumps({'candidate_sha':r.args.sha,'checks':r.rows,'public_after_probe':public},indent=2)+'\n')
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
