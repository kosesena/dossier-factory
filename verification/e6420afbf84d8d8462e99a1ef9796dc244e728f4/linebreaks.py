"""R4 frozen real HTTP/WebRouter probes, D10 classification, each bounded30s."""
import json,time
from types import SimpleNamespace
from review import Review,FIXTURE
from oracle import supported,collapse,prose,sentences
TEXT='Evidence Lab CEO: Dana Ruiz.'
args=SimpleNamespace(service='http://s1-verify-controlled-svc-r5:8081',mock='http://s1-verify-controlled-r5:8080',expected='expected-epoch0.json',out='linebreaks-r5.json',sha='e6420afbf84d8d8462e99a1ef9796dc244e728f4')
def long_sentence(n):
    prefix='Evidence Lab CEO: Dana Ruiz '
    return prefix+'a'*(n-len(prefix)-1)+'.'
cases=[
 ('extract-refused',0,.95,True,TEXT,TEXT,'Dana Ruiz'),
 ('control',0,.95,False,TEXT,TEXT,'Dana Ruiz'),
 ('one',1,.95,False,TEXT,TEXT,'Dana Ruiz'),
 ('three',3,.95,False,TEXT,TEXT,'Dana Ruiz'),
 ('successful-nonsupport-extract',0,.05,False,TEXT,'Company information unavailable.','Dana Ruiz'),
 ('unpunctuated-explicit-final-newline',0,.05,True,TEXT[:-1]+'\n',TEXT,'Dana Ruiz'),
 ('unpunctuated-earlier-line',0,.05,True,TEXT[:-1]+'\nadditional notes',TEXT,'Dana Ruiz'),
 ('cut-tail',0,.05,True,TEXT[:-1],TEXT,'Dana Ruiz'),
 ('ellipsis',0,.05,True,TEXT[:-1]+'...',TEXT,None),
 ('ellipsis-with-full-extract',0,.05,False,TEXT[:-1]+'...',TEXT,'Dana Ruiz'),
 ('header',0,.05,True,'Title: '+TEXT+'\n\nNo details.',TEXT,None),
]
for n in (299,300,301,499,500,501):
    cases.append((f'earlier-sentence-{n}',0,.05,True,long_sentence(n)+'\nadditional notes',TEXT,'Dana Ruiz' if n<=500 else None))
for n in (299,300,500):
    cases.append((f'explicit-final-newline-{n}',0,.05,True,long_sentence(n)+'\n',TEXT,'Dana Ruiz'))
cases.extend([
 ('mid-unicode',0,.05,True,'Evidence Lab CEO: Dana Ruiz … in office.',TEXT,'Dana Ruiz'),
 ('mid-dots',0,.05,True,'Evidence Lab CEO: Dana Ruiz ... in office.',TEXT,'Dana Ruiz'),
 ('leading-attached',0,.05,True,'...'+TEXT,TEXT,None),
 ('leading-detached',0,.05,True,'... '+TEXT,TEXT,None),
 ('leading-unicode',0,.05,True,'… '+TEXT,TEXT,None),
 ('leading-own-line',0,.05,True,'...\n'+TEXT,TEXT,'Dana Ruiz'),
 ('leading-content-line-ended',0,.05,True,'... '+TEXT+'\nother notes',TEXT,'Dana Ruiz'),
 ('trailing-line-ended',0,.05,True,TEXT[:-1]+'...\n',TEXT,'Dana Ruiz'),
 ('trailing-standalone',0,.05,True,'Intro. '+TEXT+' …',TEXT,'Dana Ruiz'),
 ('leading-later-sentence',0,.05,True,'... possible fragment. '+TEXT,TEXT,'Dana Ruiz'),
 ('exact300-cut',0,.05,True,long_sentence(300),TEXT,None),
 ('whole301-tail',0,.05,True,long_sentence(301),TEXT,'Dana Ruiz'),
])
cases=[('cr-final-boundary',0,.05,True,long_sentence(299)+'\r',TEXT,'Dana Ruiz'),('crlf-final-boundary',0,.05,True,long_sentence(299)+'\r\n',TEXT,'Dana Ruiz')]
# Independent expected support is fixed before any provider calls.
for label,n,delay,refuse,snippet,extracted,expected in cases:
    if expected is not None and label!='ellipsis-with-full-extract':
        assert any(supported('evidence-lab.test','ceo',line)==expected for line in sentences(snippet)),label
r=Review(args)
deadline=time.monotonic()+60
while True:
    try:
        if r.request('GET','/health',token=False)[0]==200:break
    except Exception:
        if time.monotonic()>deadline:raise
        time.sleep(.1)
for label,n,delay,refuse,snippet,extracted,expected in cases:
    r.expect('POST','/_test/reset',204,FIXTURE,token=False)
    r.token=r.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)['token']
    config={'refusals':n,'delay':delay,'extract_refuse':refuse,'snippet':snippet,'extract_text':extracted}
    r.expect('POST','/configure',200,config,admin=True)
    start=time.monotonic();r.expect('POST','/dossiers',202,{'domain':'evidence-lab.test'},key=label)
    dossier=r.terminal('evidence-lab.test',timeout=30);elapsed=time.monotonic()-start;calls=r.calls()
    field=dossier['fields']['ceo'];valid=[]
    for c in field['citations']:
        valid.append(c['provider']=='nimble' and 1<=len(c['excerpt'])<=500 and supported('evidence-lab.test','ceo',c['excerpt'])==field['value'] and any(c['url']==s['url'] and collapse(c['excerpt']) in collapse(prose(s['text'])) for call in calls if call['status']==200 for s in call.get('served',[])))
    r.record('§4/§8/D10',label+' expected CEO',field['value']==expected,field['value'],expected)
    r.record('§4/AppA',label+' valid served supporting citation',all(valid) and (bool(valid) if expected is not None else not field['citations']),field)
    r.record('§8',label+' each actual reply<=1s',all(c['seconds']<=1 for c in calls),max(c['seconds'] for c in calls))
    r.record('§8',label+' terminal<=10s',elapsed<=10,elapsed)
    r.record('§9',label+' spend reconciled<=80',dossier['spent_units']==sum(c['cost'] for c in calls)<=80,dossier['spent_units'])
    r.artifacts[label]={'config':config,'expected_ceo':expected,'elapsed_seconds':elapsed,'dossier':dossier,'calls':calls};r.save()
    print(json.dumps({'scenario':label,'expected':expected,'actual':field['value'],'elapsed':elapsed,'spent':dossier['spent_units']}),flush=True)
