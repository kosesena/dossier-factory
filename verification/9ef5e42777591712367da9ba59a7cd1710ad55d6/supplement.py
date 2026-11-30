"""Remaining finite C08 cases: semantic invalid state and clock/mid-refresh snapshot."""
import copy
import json
import time
from types import SimpleNamespace
from review import Review

args=SimpleNamespace(service='http://s1-verify-svc-r1:8081',mock='http://web:8080',expected='expected-epoch0.json',out='supplement-r1.json',sha='9ef5e42777591712367da9ba59a7cd1710ad55d6')
r=Review(args)
r.reset()
_,dossier,_=r.build('quillmate.test')
exported=r.expect('GET','/_test/export',200,token=False)
def headcount(doc): doc['state']['dossiers'][0]['fields']['headcount_range']['value']='invalid-range'
def year(doc): doc['state']['dossiers'][0]['fields']['founded_year']['value']=1700
def excerpt(doc): doc['state']['dossiers'][0]['fields']['legal_name']['citations'][0]['excerpt']=''
def identifier(doc): doc['state']['dossiers'][0]['dossier_id']='d'*65
for label,mutate in [('headcount outside enum',headcount),('founded year below 1800',year),('empty citation excerpt',excerpt),('ID longer than 64',identifier)]:
    r.expect('POST','/_test/import',204,exported,token=False)
    invalid=copy.deepcopy(exported)
    mutate(invalid)
    status,_,_=r.request('POST','/_test/import',invalid,token=False)
    current=r.request('GET','/dossiers/quillmate.test')[1]
    r.record('§10/§4/AppA','invalid state '+label+' rejected atomically',status==422 and current==dossier,{'status':status,'unchanged':current==dossier},'422 and unchanged')
r.expect('POST','/_test/import',204,exported,token=False)
r.expect('POST','/_test/clock',204,{'now':'2026-04-01T09:00:00+00:00'},token=False)
r.expect('POST','/_test/import',204,exported,token=False)
r.expect('POST','/_test/clock',422,{'now':'2026-03-15T09:00:00+00:00'},token=False)
r.fault('delay',2)
r.expect('POST','/dossiers/quillmate.test/refresh',202,key='mid-refresh')
time.sleep(.1)
mid=r.expect('GET','/_test/export',200,token=False)
r.expect('POST','/_test/import',204,mid,token=False)
restored=r.expect('GET','/dossiers/quillmate.test',200)
r.record('§10','mid-refresh import restores previous complete dossier',restored==dossier)
time.sleep(3)
r.record('§10/G3','mid-refresh stale completion cannot change imported dossier',r.request('GET','/dossiers/quillmate.test')[1]==dossier)
r.save()
print(json.dumps([row for row in r.rows if not row['ok']],indent=2))
