"""S15: a new batch's single first build must reconcile with batch spending."""
from types import SimpleNamespace
from pathlib import Path
from copy import deepcopy
import json,time
from http_base import Review
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:19061',mock='http://127.0.0.1:19062',expected=str(H/'expected-scope.json'),sha='c5f409a582b17aa3c9957c5e00a7b0e40a66a16a'))
r.reset()
original=r.expect('POST','/batches',202,{'domains':['origin-scope-lab.test'],'budget_units':80},key='single-batch')
dossier=r.terminal('origin-scope-lab.test',30)
batch=r.expect('GET','/batches/'+original['batch_id'],200)
units=sum(c['cost'] for c in r.calls())
r.record('S4 Batches','valid one first build reconciled',units>0 and batch['spent_units']==dossier['spent_units']==units,{'batch':batch['spent_units'],'dossier':dossier['spent_units'],'external':units})
valid=r.request('GET','/_test/export',token=False)[1]
r.expect('POST','/_test/import',204,valid,token=False)
r.record('§10','valid roundtrip identical',r.request('GET','/_test/export',token=False)[1]==valid)
bad=deepcopy(valid);bad['state']['batches'][0]['spent_units']=units+1
status,response,_=r.request('POST','/_test/import',bad,token=False)
r.record('§10/S4 Batches','inconsistent batch spend rejected422',status==422 and response.get('error',{}).get('code')=='validation_failed',{'status':status,'response':response})
r.record('§10','inconsistent batch spend atomic',r.request('GET','/_test/export',token=False)[1]==valid)
public_batch=r.request('GET','/batches/'+original['batch_id'])[1]
r.expect('POST','/_test/import',204,valid,token=False)
(H/'import-batch.json').write_text(json.dumps({'candidate_sha':r.args.sha,'checks':r.rows,'original':original,'valid_batch':batch,'dossier':dossier,'public_after_probe':public_batch,'external_units':units},indent=2)+'\n')
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
