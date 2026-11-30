"""S15 finite malformed and derived-origin/member import guards; atomicity."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
from http_base import Review
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:19021',mock='http://127.0.0.1:19022',expected=str(H/'expected-standing.json'),out=str(H/'import-matrix.json'),sha='b7b0aaeef157b338b7d6df322785da72dab35d55'))
valid=r.request('GET','/_test/export',token=False)[1]
def dossier(x):return x['state']['dossiers'][0]
def build(x):return next(b for b in reversed(dossier(x)['builds']) if b['outcome']=='ready')
def candidate(x):return next(c for p in build(x)['versions'] for c in p['candidates'])
def member(x):return next(c for c in build(x)['fields']['investors']['candidates'])
cases=[('unknown candidate field',lambda x:candidate(x).__setitem__('field','bogus')),
('title on fact',lambda x:candidate(x).__setitem__('title','cto')),
('bad provider',lambda x:candidate(x).__setitem__('provider','bogus')),
('bad kind',lambda x:candidate(x).__setitem__('kind','bogus')),
('bad origin shape',lambda x:candidate(x).__setitem__('origin',[])),
('missing origin',lambda x:candidate(x).pop('origin')),
('derived origins mismatch',lambda x:build(x)['fields']['ceo'].__setitem__('origins',['bogus.test'])),
('derived corroboration mismatch',lambda x:build(x)['fields']['ceo'].__setitem__('corroborated',not build(x)['fields']['ceo']['corroborated'])),
('derived since mismatch',lambda x:build(x)['fields']['ceo'].__setitem__('corroborated_since','2099-01-01T00:00:00Z')),
('investor member omitted',lambda x:build(x)['fields']['investors'].__setitem__('value',None)),
('investor selected toggled',lambda x:member(x).__setitem__('selected',not member(x)['selected'])),
('investor list wrong shape',lambda x:build(x)['fields']['investors'].__setitem__('value','Bluebird Capital')),
('investor citations omitted',lambda x:build(x)['fields']['investors'].__setitem__('citations',[])),
('unknown outcome',lambda x:build(x).__setitem__('outcome','bogus')),
('history bad shape',lambda x:dossier(x).__setitem__('history',[])),
('versions bad shape',lambda x:build(x).__setitem__('versions',{}))]
try:
 r.expect('POST','/_test/import',204,valid,token=False)
 r.record('§10','real standing export identical control',r.request('GET','/_test/export',token=False)[1]==valid)
 for name,mutate in cases:
    bad=deepcopy(valid);mutate(bad)
    status,response,_=r.request('POST','/_test/import',bad,token=False)
    r.record('§10',name+'422',status==422 and response.get('error',{}).get('code')=='validation_failed',{'status':status,'response':response})
    r.record('§10',name+' atomic',r.request('GET','/_test/export',token=False)[1]==valid)
    if status!=422:r.expect('POST','/_test/import',204,valid,token=False)
 for raw in (b'{',b'null',b'[]',b'{}',b'true',b'1'):
    status,response,_=r.request('POST','/_test/import',raw=raw,token=False)
    r.record('§5/10','malformed envelope no5xx '+raw.decode(),400<=status<500,status)
    r.record('§10','malformed envelope atomic',r.request('GET','/_test/export',token=False)[1]==valid)
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
