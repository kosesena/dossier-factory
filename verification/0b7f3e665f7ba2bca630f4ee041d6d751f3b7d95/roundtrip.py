"""Positive boundary for exactly-one-www normalization and import validation."""
import json
from types import SimpleNamespace
from review import Review
args=SimpleNamespace(service='http://s1-verify-svc-r2:8081',mock='http://web:8080',expected='expected-epoch0.json',out='roundtrip-r2.json',sha='0b7f3e665f7ba2bca630f4ee041d6d751f3b7d95')
r=Review(args);r.reset()
original=r.expect('POST','/dossiers',202,{'domain':'www.www.example.test'},key='www-boundary')
# Address the original raw domain, since normalization removes exactly one www.
dossier=r.terminal('www.www.example.test')
r.record('§4','one www removed',dossier['domain']=='www.example.test',dossier['domain'])
exported=r.expect('GET','/_test/export',200,token=False)
r.expect('POST','/_test/import',204,exported,token=False)
r.record('§10','www boundary export round trip identical',r.request('GET','/_test/export',token=False)[1]==exported)
replay=r.expect('POST','/dossiers',200,{'domain':'www.www.example.test'},key='www-boundary')
r.record('§7/§10','www original replay preserved',replay==original)
r.record('§10','www identity/token preserved',r.request('GET','/dossiers/www.www.example.test')[1]==dossier)
r.save()
