"""Approved realHTTP P3/P5 served-text independence controls;30s/case."""
import json,time
from types import SimpleNamespace
from review import Review,FIXTURE
from oracle import supported,collapse,prose
URL='https://evidence-lab.test/team';TEXT='Evidence Lab CEO: Dana Ruiz.';FUNDING='Evidence Lab raised $12M.'
args=SimpleNamespace(service='http://s1-verify-research-fault-r5:8081',mock='http://s1-verify-controlled-r5:8080',expected='expected-epoch0.json',out='research-fault-r5.json',sha='e6420afbf84d8d8462e99a1ef9796dc244e728f4')
r=Review(args)
import urllib.request
deadline=time.monotonic()+60
while True:
    try:
        if urllib.request.urlopen(args.service+'/health',timeout=2).status==200:break
    except Exception:
        if time.monotonic()>deadline:raise
        time.sleep(.1)
cases=[
 ('p3-later-snippet-extract-success',{'mode':'repeated','snippet':TEXT,'extract_text':'Company information unavailable.'},'ceo','Dana Ruiz'),
 ('p3-later-snippet-extract-refused',{'mode':'repeated','snippet':TEXT,'extract_refuse':True},'ceo','Dana Ruiz'),
 ('p3-first-snippet-control',{'mode':'first','snippet':TEXT,'extract_text':'Company information unavailable.'},'ceo','Dana Ruiz'),
 ('p5-research-same-extracted-url',{'mode':'research','snippet':'Company information unavailable.','extract_text':'Company information unavailable.','funding_url':URL},'funding_total',12000000),
 ('p5-research-unextracted-control',{'mode':'research','snippet':'Company information unavailable.','extract_text':'Company information unavailable.'},'funding_total',12000000),
 ('p5-header-only-negative',{'mode':'research','snippet':'Company information unavailable.','extract_text':'Facts: '+FUNDING+'\n\nCompany information unavailable.','funding_url':URL},'funding_total',None),
]
assert supported('evidence-lab.test','ceo',TEXT)=='Dana Ruiz'
assert supported('evidence-lab.test','funding_total',FUNDING)==12000000
for label,config,field,expected in [cases[3]]:
    config={'refusals':0,'delay':.05,**config}
    r.expect('POST','/_test/reset',204,FIXTURE,token=False)
    r.token=r.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)['token']
    r.expect('POST','/configure',200,config,admin=True)
    start=time.monotonic();r.expect('POST','/dossiers',202,{'domain':'evidence-lab.test'},key=label)
    dossier=r.terminal('evidence-lab.test',timeout=30);elapsed=time.monotonic()-start;calls=r.calls();f=dossier['fields'][field]
    valid=all(c['provider']=='nimble' and 1<=len(c['excerpt'])<=500 and supported('evidence-lab.test',field,c['excerpt'])==f['value'] and any(s['url']==c['url'] and collapse(c['excerpt']) in collapse(prose(s['text'])) for call in calls if call['status']==200 for s in call.get('served',[])) for c in f['citations'])
    r.record('§4/D4',label+' independent served value',f['value']==expected,f['value'],expected)
    r.record('§4/AppA',label+' supporting served citations',valid and bool(f['citations'])==(expected is not None),f)
    extracts=[c for c in calls if c['path'].endswith('/extract')]
    successful_searches=[c for c in calls if c['path'].endswith('/search') and c['status']==200]
    r.record('§4',label+' exactly one successful domain search',sum(c['query']=='evidence-lab.test' for c in successful_searches)==1)
    if label.startswith('p3-later'):
        r.record('§4',label+' domain then targeted served different snippets',any(c['query']=='evidence-lab.test' and c['served'] for c in successful_searches) and any(c['query']!='evidence-lab.test' and any(s['text']==TEXT for s in c['served']) for c in successful_searches))
        r.record('diagnostic',label+' extraction deduped once per URL',len(extracts)==(4 if config.get('extract_refuse') else 1),len(extracts))
    r.record('§8',label+' terminal<=10s',elapsed<=10,elapsed)
    r.record('§9',label+' external spend reconciled<=80',dossier['spent_units']==sum(c['cost'] for c in calls)<=80,dossier['spent_units'])
    r.artifacts[label]={'config':config,'field':field,'expected':expected,'dossier':dossier,'calls':calls,'elapsed_seconds':elapsed};r.save()
    print(json.dumps({'scenario':label,'actual':f['value'],'expected':expected,'seconds':elapsed,'units':dossier['spent_units']}),flush=True)
