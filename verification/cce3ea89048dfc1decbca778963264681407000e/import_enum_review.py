"""Finite §5/10 enum/key/shape matrix, derived before reading builder tests.
Real two-build valid control. No exports or credentials are written.
"""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from http_base import Review
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:18921',mock='http://127.0.0.1:18922',expected=str(H/'expected-temporal.json')))
def ds(d):return d['state']['dossiers'][0]
def cs(d):return [c for v in ds(d)['builds'][0]['versions'] for c in v['candidates']]
def ordinary(d):return next(c for c in cs(d) if c['field']=='ceo')
def executive(d):return next(c for c in cs(d) if c['field']=='executives')
def assign(obj,k,v):obj[k]=v
def rename(obj,k,new):obj[new]=obj.pop(k)
cases=[('unknown candidate field',lambda d:assign(ordinary(d),'field','bogus')),
 ('unknown executive title',lambda d:assign(executive(d),'title','bogus')),
 ('title on ordinary candidate',lambda d:assign(ordinary(d),'title','cfo')),
 ('unknown history field',lambda d:rename(ds(d)['history'],'ceo','bogus')),
 ('unknown history type',lambda d:assign(ds(d)['history']['ceo'][0],'type','bogus')),
 ('unknown feed field',lambda d:assign(d['state']['changes'][0],'field','bogus')),
 ('unknown feed type',lambda d:assign(d['state']['changes'][0],'type','bogus')),
 ('unknown build outcome',lambda d:assign(ds(d)['builds'][0],'outcome','bogus')),
 ('unknown provider',lambda d:assign(ordinary(d),'provider','bogus')),
 ('unknown kind',lambda d:assign(ordinary(d),'kind','bogus'))]
slots=[('candidate field',ordinary,'field'),('candidate title',executive,'title'),
 ('provider',ordinary,'provider'),('kind',ordinary,'kind'),
 ('history type',lambda d:ds(d)['history']['ceo'][0],'type'),
 ('feed field',lambda d:d['state']['changes'][0],'field'),
 ('feed type',lambda d:d['state']['changes'][0],'type'),
 ('build outcome',lambda d:ds(d)['builds'][0],'outcome')]
for label,get,key in slots:
 for value in (None,False,17,[],{},''):
  # A null kind is valid for upgraded nimble evidence; omitting that valid enum
  # from a malformed-value matrix avoids claiming the model forbids it.
  if label=='kind' and value is None:continue
  cases.append((label+' wrong shape '+json.dumps(value),lambda d,g=get,k=key,v=value:assign(g(d),k,deepcopy(v))))
 cases.append((label+' missing',lambda d,g=get,k=key:g(d).pop(k)))
cases += [('missing state',lambda d:d.pop('state')),('unknown state part',lambda d:assign(d['state'],'unexpected',[])),
 ('wrong track',lambda d:assign(d,'track','bogus')),('wrong schema',lambda d:assign(d['state'],'schema',999))]
try:
 r.reset()
 for i in range(2):
  r.expect('POST','/_mock/epoch',204,{'epoch':i},admin=True,token=False)
  r.expect('POST','/_test/clock',204,{'now':f'2026-03-0{i+1}T09:00:00Z'},token=False)
  r.expect('POST','/dossiers' if i==0 else '/dossiers/timeline-lab.test/refresh',202,{'domain':'timeline-lab.test'} if i==0 else None,key=str(i));r.terminal('timeline-lab.test',30)
 good=r.expect('GET','/_test/export',200,token=False)
 r.expect('POST','/_test/import',204,good,token=False)
 r.record('§10','valid real export unchanged roundtrip',r.request('GET','/_test/export',token=False)[1]==good)
 for label,change in cases:
  bad=deepcopy(good);change(bad)
  status,body,_=r.request('POST','/_test/import',bad,token=False)
  r.record('§5/10',label+' rejects422',status==422 and body.get('error',{}).get('code')=='validation_failed',{'status':status})
  r.record('§10',label+' atomic',r.request('GET','/_test/export',token=False)[1]==good)
  if status!=422:r.expect('POST','/_test/import',204,good,token=False)
 for raw in (b'{',b'[]',b'null'):
  status,body,_=r.request('POST','/_test/import',raw=raw,token=False)
  r.record('§5','malformed envelope '+raw.decode(),status==400 and body.get('error',{}).get('code')=='malformed_request',{'status':status})
  r.record('§10','malformed envelope atomic',r.request('GET','/_test/export',token=False)[1]==good)
 r.expect('POST','/_test/import',204,good,token=False)
 r.record('§10','valid control still accepted after all malformed inputs',r.request('GET','/_test/export',token=False)[1]==good)
finally:
 (H/'import-enum.json').write_text(json.dumps({'candidate_sha':'cce3ea89048dfc1decbca778963264681407000e','invalid_model_cases':len(cases),'checks':r.rows},indent=2)+'\n')
print(json.dumps({'cases':len(cases),'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
