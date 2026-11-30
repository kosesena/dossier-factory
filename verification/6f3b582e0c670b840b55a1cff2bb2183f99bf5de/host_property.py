"""Finite engine-emission property: actual HTTP gather then import/disk reload."""
from pathlib import Path
from types import SimpleNamespace
import json,subprocess,time,urllib.request
from http_base import Review
from restart_review import idle_restart
H=Path(__file__).resolve().parent
SHA='6f3b582e0c670b840b55a1cff2bb2183f99bf5de'
shapes=[('bogus','bogus'),('localhost','localhost'),('under_score.test','under_score.test'),('127.0.0.1','127.0.0.1'),('[2001:DB8::1]','2001:db8::1'),('a'+chr(92)+'b.test','a'+chr(92)+'b.test'),('o.test..','o.test'),('www.www.example.test','www.example.test')]
domain='property-host-lab.test'
pages=[]
for i,(host,origin) in enumerate(shapes):
 pages.append(dict(url=f'https://news.test/property/{i}',title='Property Host Lab CEO',text=domain+' CEO: Dana Ruiz.',kind='news',published_at='2026-01-01T00:00:00Z',true_from='2025-01-01',epochs=[0],searchable=True,facts={},lineage=dict(registrant=None,canonical='https://'+host+'/x',first_published_by=None)))
(H/'host-corpus'/f'{domain}.json').write_text(json.dumps(dict(domain=domain,names=['Property Host Lab'],pages=pages,research={'nimble':{}}),indent=2)+'\n')
ledger=json.loads((H/'owned-resources.json').read_text())
cid=next(c['id'] for c in ledger['containers'] if c['name']=='s4-verify-r4-hostweb')
subprocess.run(['docker','restart',cid],check=True,capture_output=True,timeout=20)
deadline=time.monotonic()+15
while time.monotonic()<deadline:
 try:urllib.request.urlopen('http://127.0.0.1:19082/_mock/health',timeout=1).close();break
 except OSError:time.sleep(.1)
r=Review(SimpleNamespace(service='http://127.0.0.1:19081',mock='http://127.0.0.1:19082',expected=str(H/'expected-scope.json'),out=str(H/'host-property.json'),sha=SHA))
try:
 r.reset();_,d,_=r.build(domain,'host-property');field=d['fields']['ceo']
 actual={c['url']:c['origin'] for c in field['candidates']}
 wanted={p['url']:shapes[i][1] for i,p in enumerate(pages)}
 r.record('D4-11','all eight emitted origins equal independent expectations',actual==wanted,actual,wanted)
 valid=r.expect('GET','/_test/export',200,token=False)
 r.expect('POST','/_test/import',204,valid,token=False)
 r.record('D4-11','all eight exact roundtrip',r.request('GET','/_test/export',token=False)[1]==valid)
 idle_restart(r,'s4-verify-r4-hosts',domain,['2026-03-01T09:00:00Z'],['2025-01-01'])
 r.record('D4-11','all eight exact disk reload',r.request('GET','/_test/export',token=False)[1]==valid)
 r.artifacts={'dossier':d,'calls':r.calls(),'expected_origins':wanted}
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
