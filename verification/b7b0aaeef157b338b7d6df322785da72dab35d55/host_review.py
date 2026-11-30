"""D4-11/12 actual HTTP origin persistence and real accepted-S3 upgrade."""
from pathlib import Path
from types import SimpleNamespace
import json
from http_base import Review
from restart_review import idle_restart
H=Path(__file__).resolve().parent
SHA='b7b0aaeef157b338b7d6df322785da72dab35d55'
def review(port):
 return Review(SimpleNamespace(service=f'http://127.0.0.1:{port}',mock='http://127.0.0.1:19082',expected=str(H/'expected-scope.json'),out=str(H/'hosts.json'),sha=SHA))
r=review(19081);artifacts={}
try:
 for name,wanted in [('backslash',['a'+chr(92)+'b.test']),('dots',['o.test']),('dot',['news.test','wire.test']),('emptydots',['news.test','wire.test']),('unbalanced',['news.test','wire.test'])]:
  r.reset();domain=name+'-host-lab.test';response,dossier,_=r.build(domain,'host-'+name)
  field=dossier['fields']['ceo'];candidates=field['candidates']
  r.record('D4-11','two copies gathered '+name,len(candidates)==2,len(candidates))
  r.record('D4-11','exact derived origins '+name,field['origins']==wanted,field['origins'],wanted)
  r.record('D4-11','one-source versus independent source '+name,field['corroborated']==(len(wanted)>=2),field['corroborated'])
  r.record('D4-11','expected supporting value '+name,field['value']=='Dana Ruiz',field['value'])
  valid=r.expect('GET','/_test/export',200,token=False)
  r.expect('POST','/_test/import',204,valid,token=False)
  r.record('§10','host exact roundtrip '+name,r.request('GET','/_test/export',token=False)[1]==valid)
  r.record('D4-11','public origins after import '+name,r.request('GET','/dossiers/'+domain)[1]==dossier)
  restarted=idle_restart(r,'s4-verify-r3-hosts',domain,['2026-03-01T09:00:00Z'],['2025-01-01'])
  r.record('D4-11','whole host export after disk reload '+name,r.request('GET','/_test/export',token=False)[1]==valid)
  r.record('§7','host replay '+name,r.expect('POST','/dossiers',200,{'domain':domain},key='host-'+name)==response)
  artifacts[name]={'dossier':dossier,'calls':r.calls(),'restart':restarted}
 # Accepted S3 really gathers uppercase/trailing-dot URL in epoch0. S4 derives
 # x.test on upgrade; epoch1 gathers another URL on x.test, not a second origin.
 old=review(19083);old.reset();domain='upgrade-host-lab.test'
 oldresponse,olddossier,_=old.build(domain,'upgrade-origin')
 r.record('D4-12','real S3 URL spelling control',olddossier['fields']['ceo']['candidates'][0]['url']=='https://X.test./old')
 export=old.expect('GET','/_test/export',200,token=False);r.token=old.token
 r.expect('POST','/_test/import',204,export,token=False)
 first=r.expect('GET','/dossiers/'+domain,200)
 r.record('D4-12','imported URL-host origin',first['fields']['ceo']['origins']==['x.test'],first['fields']['ceo'])
 r.expect('POST','/_mock/epoch',204,{'epoch':1},admin=True,token=False)
 r.expect('POST','/_test/clock',204,{'now':'2026-03-02T09:00:00Z'},token=False)
 r.expect('POST','/dossiers/'+domain+'/refresh',202,key='new-spelling');second=r.terminal(domain,30)
 f=second['fields']['ceo']
 r.record('D4-12','new URL same single origin',f['origins']==['x.test'] and f['corroborated'] is False and f['corroborated_since'] is None,f)
 valid=r.expect('GET','/_test/export',200,token=False);r.expect('POST','/_test/import',204,valid,token=False)
 idle_restart(r,'s4-verify-r3-hosts',domain,['2026-03-01T09:00:00Z','2026-03-02T09:00:00Z'],['2025-01-01'])
 r.record('D4-12','upgrade then build exact reload',r.request('GET','/_test/export',token=False)[1]==valid)
 r.rows.extend(old.rows);artifacts['upgrade']={'old_dossier':olddossier,'upgraded':first,'refreshed':second}
finally:
 r.artifacts=artifacts;r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
