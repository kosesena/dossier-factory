"""S15 changed researched/first-build model, valid controls and atomic rejection."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import json,time,urllib.request
from http_base import Review
from restart_review import idle_restart
H=Path(__file__).resolve().parent;SHA='b7b0aaeef157b338b7d6df322785da72dab35d55'
def reviewer(port,mock):return Review(SimpleNamespace(service=f'http://127.0.0.1:{port}',mock=f'http://127.0.0.1:{mock}',expected=str(H/'expected-scope.json'),out=str(H/'batch-model.json'),sha=SHA))
r=reviewer(19061,19062)
try:
 r.reset();domain='origin-scope-lab.test';body={'domains':[domain],'budget_units':80}
 response=r.expect('POST','/batches',202,body,key='model');d=r.terminal(domain,30)
 valid=r.expect('GET','/_test/export',200,token=False)
 r.expect('POST','/_test/import',204,valid,token=False)
 r.record('S4 Batches','valid first-build membership',valid['state']['batches'][0]['researched']==[domain])
 def mutate(label,fn):
  bad=deepcopy(valid);fn(bad['state']);status,result,_=r.request('POST','/_test/import',bad,token=False)
  r.record('§10/S4 Batches',label+' 422',status==422 and result.get('error',{}).get('code')=='validation_failed',{'status':status,'response':result})
  r.record('§10',label+' atomic',r.request('GET','/_test/export',token=False)[1]==valid)
  if status!=422:r.expect('POST','/_test/import',204,valid,token=False)
 for delta in (-1,1):mutate('batch spend delta '+str(delta),lambda s,n=delta:s['batches'][0].update(spent_units=s['batches'][0]['spent_units']+n))
 mutate('duplicate researched domain',lambda s:s['batches'][0].update(researched=[domain,domain]))
 mutate('unlisted researched domain',lambda s:s['batches'][0].update(researched=['unlisted.test']))
 mutate('missing researched with billed spend',lambda s:s['batches'][0].update(researched=[]))
 mutate('researched wrong shape',lambda s:s['batches'][0].update(researched={domain:True}))
 mutate('batch nonexistent owner',lambda s:s['batches'][0].update(user_id='missing'))
 def duplicate(s):
  b=deepcopy(s['batches'][0]);b['batch_id']='duplicate-first-build-claim';s['batches'].append(b)
 mutate('first build claimed twice',duplicate)
 # A later dossier refresh does not belong to the original batch.
 old=r.expect('GET','/batches/'+response['batch_id'],200)
 r.expect('POST','/dossiers/'+domain+'/refresh',202,key='later');r.terminal(domain,30)
 after=r.expect('GET','/batches/'+response['batch_id'],200)
 r.record('S4 Batches','later refresh excluded from batch',after==old)
 again=r.expect('GET','/_test/export',200,token=False);r.expect('POST','/_test/import',204,again,token=False)
 r.record('§10','later-refresh batch roundtrip exact',r.request('GET','/_test/export',token=False)[1]==again)
 # Export deliberately omits running work; importing then refreshing creates a
 # new first completed build, which the old batch must not retrospectively own.
 source=reviewer(19045,19022);dest=reviewer(19041,19032);source.reset()
 req=urllib.request.Request('http://127.0.0.1:19044/_barrier/config',data=json.dumps({'mode':'hold'}).encode(),headers={'Content-Type':'application/json'})
 urllib.request.urlopen(req,timeout=3).close()
 pending=source.expect('POST','/batches',202,{'domains':['standing-lab.test'],'budget_units':80},key='mid-batch')
 deadline=time.monotonic()+5
 while time.monotonic()<deadline:
  current=source.request('GET','/batches/'+pending['batch_id'])[1]
  if current['spent_units']>=35:break
  time.sleep(.02)
 source.record('S15 positive','held batch reservations arrived',current['state']=='running' and current['spent_units']>=35,current)
 exported=source.expect('GET','/_test/export',200,token=False)
 source.record('§10','running snapshot excludes unsettled batch',exported['state']['batches'][0]['spent_units']==0 and exported['state']['batches'][0]['researched']==[])
 dest.token=source.token;dest.expect('POST','/_test/import',204,exported,token=False)
 source.expect('POST','/_test/import',204,exported,token=False)
 dest.expect('POST','/_mock/reset',204,{'epoch':0},admin=True,token=False)
 dest.expect('POST','/dossiers/standing-lab.test/refresh',202,key='after-snapshot');dest.terminal('standing-lab.test',30)
 imported_batch=dest.expect('GET','/batches/'+pending['batch_id'],200)
 dest.record('S4 Batches','fresh post-import build excluded from old batch',imported_batch['state']=='done' and imported_batch['spent_units']==0,imported_batch)
 final=dest.expect('GET','/_test/export',200,token=False);dest.expect('POST','/_test/import',204,final,token=False)
 idle_restart(dest,'s4-verify-r3-load','standing-lab.test',[],[])
 dest.record('§10','mid-batch import refresh reload exact',dest.request('GET','/_test/export',token=False)[1]==final)
 r.rows.extend(source.rows);r.rows.extend(dest.rows)
 r.artifacts={'initial_dossier':d,'original_batch':old,'after_later_refresh':after,'snapshot_public_batch':imported_batch}
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
