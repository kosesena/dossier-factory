"""S09/S10 remaining key, precedence and existing-state paths; bounded local HTTP."""
from pathlib import Path
from types import SimpleNamespace
from batch_review import BatchReview
import time
H=Path(__file__).parent
r=BatchReview(SimpleNamespace(service='http://127.0.0.1:19031',mock='http://127.0.0.1:19032',expected=str(H/'expected-epoch0.json'),out=str(H/'batch-edges.json'),sha='6f3b582e0c670b840b55a1cff2bb2183f99bf5de'))
try:
 r.reset(); before=r.digest()
 for i,b in enumerate([None,'1',True,1.0,[],{}]):
  r.expect('POST','/batches',422,{'domains':False,'budget_units':b},key='bad'+str(i),code='validation_failed')
  r.same('combined invalid remains atomic',r.digest(),before)
 r.expect('POST','/batches',400,{'domains':['key.test'],'budget_units':1},key='',code='missing_idempotency_key')
 for n in (1,255):
  b=r.expect('POST','/batches',202,{'domains':['key'+str(n)+'.test'],'budget_units':1},key='x'*n)
  r.terminal_batch(b['batch_id'])
 r.reset();r.fault('delay',.9)
 r.expect('POST','/dossiers',202,{'domain':'building.test'},key='create')
 r.record('S10','positive existing building',r.request('GET','/dossiers/building.test')[1]['state']=='building')
 b=r.expect('POST','/batches',202,{'domains':['building.test'],'budget_units':1},key='existing-building')
 r.record('S10','existing running build adds no batch work',b['state']=='done' and b['spent_units']==0 and b['dossiers'][0]['state']=='building',b)
 r.terminal('building.test')
 r.reset();r.fault('error');r.expect('POST','/dossiers',202,{'domain':'failed.test'},key='create');d=r.terminal('failed.test',30)
 r.record('S10','positive existing failed',d['state']=='failed')
 count=len(r.calls());b=r.expect('POST','/batches',202,{'domains':['failed.test'],'budget_units':1},key='existing-failed')
 r.record('S10','failed existing adds no work',b['state']=='done' and b['spent_units']==0 and len(r.calls())==count,b)
finally:r.save()
