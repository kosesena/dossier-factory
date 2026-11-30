"""D4-13 real S3 zoned-URL upgrade and own-URL fallback atomic controls."""
import json,subprocess,time,urllib.request
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
from http_base import Review
from restart_review import idle_restart
H=Path(__file__).resolve().parent
domain='fallback-host-lab.test';url='https://[fe80::1%25en0]/old';wanted='fe80::1%25en0'
company=dict(domain=domain,names=['Fallback Host Lab'],pages=[dict(url=url,title='Fallback Host Lab CEO',text='Fallback Host Lab CEO: Dana Ruiz.',kind='news',published_at='2026-01-01T00:00:00Z',true_from='2025-01-01',epochs=[0],searchable=True,facts={},lineage=dict(registrant=None,canonical=None,first_published_by=None))],research={'nimble':{}})
(H/'host-corpus'/f'{domain}.json').write_text(json.dumps(company,indent=2)+'\n')
ledger=json.loads((H/'owned-resources.json').read_text())
cid=next(x['id'] for x in ledger['containers'] if x['name']=='s4-verify-r4-hostweb')
subprocess.run(['docker','restart',cid],check=True,capture_output=True,timeout=20)
end=time.monotonic()+15
while True:
 try:urllib.request.urlopen('http://127.0.0.1:19082/_mock/health',timeout=1).close();break
 except OSError:
  if time.monotonic()>end:raise
  time.sleep(.1)
def review(port):return Review(SimpleNamespace(service=f'http://127.0.0.1:{port}',mock='http://127.0.0.1:19082',expected=str(H/'expected-scope.json'),out=str(H/'fallback.json'),sha='6f3b582e0c670b840b55a1cff2bb2183f99bf5de'))
r=review(19081);old=review(19083)
def replace(x,value):
 if isinstance(x,dict):
  for k,v in x.items():
   if k=='origin':x[k]=value
   elif k=='origins':x[k]=[value] if v else []
   else:replace(v,value)
 elif isinstance(x,list):
  for v in x:replace(v,value)
try:
 old.reset();_,source,_=old.build(domain,'zone-source')
 r.record('D4-13','real S3 zoned URL gathered',source['fields']['ceo']['candidates'][0]['url']==url)
 document=old.expect('GET','/_test/export',200,token=False);r.token=old.token
 r.expect('POST','/_test/import',204,document,token=False)
 current=r.expect('GET','/dossiers/'+domain,200)
 r.record('D4-13','upgrade preserves own URL fallback',current['fields']['ceo']['origins']==[wanted],current['fields']['ceo']['origins'],[wanted])
 valid=r.expect('GET','/_test/export',200,token=False)
 r.expect('POST','/_test/import',204,valid,token=False)
 r.record('§10','fallback exact roundtrip',r.request('GET','/_test/export',token=False)[1]==valid)
 idle_restart(r,'s4-verify-r4-hosts',domain,['2026-03-01T09:00:00Z'],['2025-01-01'])
 r.record('D4-13','fallback exact disk reload',r.request('GET','/_test/export',token=False)[1]==valid)
 for value in ['fe80::2%25other','2001:DB8::1','not/a/domain']:
  bad=deepcopy(valid);replace(bad,value)
  r.expect('POST','/_test/import',422,bad,token=False,code='validation_failed')
  r.record('§10','wrong fallback atomic '+value,r.request('GET','/_test/export',token=False)[1]==valid)
 good=deepcopy(valid);replace(good,'example.test')
 r.expect('POST','/_test/import',204,good,token=False)
 r.record('D4-13','ordinary emittable still valid on unusable URL',r.request('GET','/_test/export',token=False)[1]==good)
 r.expect('POST','/_test/import',204,valid,token=False)
 r.rows.extend(old.rows)
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
