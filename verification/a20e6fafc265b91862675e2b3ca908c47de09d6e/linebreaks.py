"""R4 frozen real HTTP/WebRouter probes, D10 classification, each bounded30s."""
import json,time
from types import SimpleNamespace
from review import Review,FIXTURE
from oracle import supported,collapse,prose,sentences
TEXT='Evidence Lab CEO: Dana Ruiz.'
args=SimpleNamespace(service='http://s1-verify-controlled-svc-r6:8081',mock='http://s1-verify-controlled-r6:8080',expected='expected-epoch0.json',out='linebreaks-r6.json',sha='a20e6fafc265b91862675e2b3ca908c47de09d6e')
def long_sentence(n):
    prefix='Evidence Lab CEO: Dana Ruiz '
    return prefix+'a'*(n-len(prefix)-1)+'.'
cases=[]
for name,br in [('lf','\n'),('cr','\r'),('crlf','\r\n'),('unicode','\u2028')]:
    for shape,snippet in [('299',long_sentence(299)+br),('exact300',long_sentence(300-len(br))+br),('ellipsis-end',TEXT[:-1]+'...'+br),('leading-content','... '+TEXT+br)]:
        cases.append((name+'-'+shape,0,.05,True,snippet,TEXT,'Dana Ruiz'))
for label,snippet in [('no-break-300',long_sentence(300)),('spaces-not-break',long_sentence(299)+' '),('ellipsis-spaces',TEXT[:-1]+'...   ')]:
    cases.append((label,0,.05,True,snippet,TEXT,None))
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
