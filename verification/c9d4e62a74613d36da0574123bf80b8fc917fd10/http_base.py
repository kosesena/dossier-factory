"""Bounded black-box S1 checks. No credentials or full exports are written.

python review.py --service http://127.0.0.1:PORT --mock http://127.0.0.1:PORT
  --expected expected-epoch0.json --out results.json --sha FULL_SHA
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request
import uuid
from support_oracle import PHRASES, supported, collapse, prose

FIXTURE={'now':'2026-03-01T09:00:00+00:00','users':[
    {'id':'u_ada','email':'ada@example.com','password':'correct horse','display_name':'Ada'},
    {'id':'u_bob','email':'bob@example.com','password':'correct horse','display_name':'Bob'}]}

class Review:
    def __init__(self,args):
        self.args=args
        self.rows=[]
        self.artifacts={}
        self.expected=json.loads(Path(args.expected).read_text())
        self.token=None

    def record(self,clause,label,ok,actual=None,expected=None):
        row={'clause':clause,'check':label,'ok':bool(ok)}
        if actual is not None: row['actual']=actual
        if expected is not None: row['expected']=expected
        self.rows.append(row)
        print(('OK ' if ok else 'FAIL ')+label,flush=True)
        return ok

    def request(self,method,path,body=None,*,raw=None,token=True,key=None,admin=False):
        headers={'Content-Type':'application/json; charset=utf-8'}
        if token and self.token: headers['Authorization']='Bearer '+self.token
        if isinstance(token,str): headers['Authorization']='Bearer '+token
        if key is not None: headers['Idempotency-Key']=key
        if admin: headers['X-Mock-Admin']='local-admin'
        data=raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req=urllib.request.Request((self.args.mock if admin else self.args.service)+path,data=data,headers=headers,method=method)
        started=time.monotonic()
        try:
            response=urllib.request.urlopen(req,timeout=10 if path.startswith('/_test/') else 5)
        except urllib.error.HTTPError as exc:
            response=exc
        with response:
            payload=response.read()
            value=json.loads(payload) if payload else None
            return response.status,value,time.monotonic()-started

    def expect(self,method,path,status,body=None,*,code=None,clause='§5',**kwargs):
        actual,value,elapsed=self.request(method,path,body,**kwargs)
        self.record(clause,f'{method} {path} status {status}',actual==status,actual,status)
        if code:
            self.record(clause,f'{path} error {code}',isinstance(value,dict) and value.get('error',{}).get('code')==code,value)
        self.record('§2',f'{method} {path} timeout',elapsed<(10 if path.startswith('/_test/') else 5),round(elapsed,4))
        return value

    def reset(self):
        self.expect('POST','/_test/reset',204,FIXTURE,token=False,clause='§3.3')
        self.expect('POST','/_mock/reset',204,{'epoch':0},admin=True,token=False)
        login=self.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False,clause='§6')
        self.token=login['token']
        return login

    def calls(self):
        return self.request('GET','/_mock/log',admin=True)[1]['calls']

    def fault(self,mode,seconds=None):
        for provider in ('nimble','tavily'):
            body={'provider':provider,'methods':['search','extract','research'],'mode':mode}
            if seconds is not None: body['seconds']=seconds
            self.expect('POST','/_mock/faults',204,body,admin=True,token=False)

    def build(self,domain,key=None):
        started=time.monotonic()
        body=self.expect('POST','/dossiers',202,{'domain':domain},key=key or uuid.uuid4().hex,clause='§8')
        dossier=self.terminal(domain)
        elapsed=time.monotonic()-started
        self.record('§8',f'{domain} fast terminal <=10s',elapsed<=10,round(elapsed,4))
        return body,dossier,elapsed

    def terminal(self,domain,timeout=12):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            status,dossier,_=self.request('GET','/dossiers/'+domain)
            if status!=200: raise AssertionError((status,dossier))
            if dossier['state']!='building': return dossier
            time.sleep(.05)
        raise TimeoutError('Build did not terminate within externally bounded poll: '+domain)

    def citation_checks(self,domain,dossier,calls):
        fields=dossier['fields']
        self.record('§4',f'{domain} exactly six fields',set(fields)==set(PHRASES))
        correct=0
        for field in PHRASES:
            f=fields[field]
            expected={json.dumps(e['value'],ensure_ascii=False) for e in self.expected['companies'][domain][field]}
            valid=f['value'] is not None and json.dumps(f['value'],ensure_ascii=False) in expected
            self.record('§4',f'{domain}/{field} completeness',bool(expected)==(f['status']=='known'),f['status'],bool(expected))
            if f['value'] is None:
                self.record('§4',f'{domain}/{field} unknown shape',f['status']=='unknown' and f['citations']==[])
                continue
            self.record('§4',f'{domain}/{field} supported value',valid,f['value'])
            self.record('§4',f'{domain}/{field} nonempty citations',bool(f['citations']))
            citations_ok=bool(f['citations'])
            for citation in f['citations']:
                excerpt=citation['excerpt']
                support=supported(domain,field,excerpt)==f['value'] and 1<=len(excerpt)<=500
                served=any(c['provider']==citation['provider'] and s['url']==citation['url'] and collapse(excerpt) in collapse(prose(s['text'])) for c in calls for s in c.get('served',[]))
                self.record('§1.1/AppA',f'{domain}/{field} citation supports',support,citation)
                self.record('§4',f'{domain}/{field} citation served as prose',served,citation)
                citations_ok &= support and served
            correct+=int(valid and citations_ok)
        return correct

    def cost_checks(self,domain,dossier,calls):
        units=0
        for call in calls:
            cost=0
            if call['status']<400:
                if call['method']=='search': cost={'nimble':{'lite':1,'fast':5,'deep':15},'tavily':{'lite':8,'fast':16,'deep':16}}[call['provider']][call['depth']]
                elif call['method']=='extract': cost=len(call['urls'])*(1 if call['provider']=='nimble' else 2)
                elif call['method']=='research': cost=25
                else: self.record('§2',f'{domain} permitted method',False,call['method'])
            self.record('§9',f'{domain} independent call price seq {call["seq"]}',cost==call['cost'],call['cost'],cost)
            units+=cost
        self.record('§9',f'{domain} spend <=80',units<=80,units)
        self.record('§8–9',f'{domain} spent matches external log',dossier['spent_units']==units,dossier['spent_units'],units)
        exact=[c for c in calls if c['method']=='search' and c['status']<400 and c['query']==domain]
        self.record('§4',f'{domain} exact-domain search once',len(exact)==1,len(exact))
        for c in calls:
            if c['method']=='research':
                self.record('§9',f'{domain} research all properties',set(c['fields'] or [])==set(PHRASES))
                self.record('§9',f'{domain} research names domain',domain in c['query'])
        return units

    def corpus(self):
        totals=[]
        for domain in sorted(self.expected['companies']):
            self.reset()
            _,dossier,elapsed=self.build(domain)
            calls=self.calls()
            self.record('§8',domain+' ready',dossier['state']=='ready',dossier['state'])
            self.record('§8',domain+' researched_at request clock',dossier['researched_at']==FIXTURE['now'],dossier['researched_at'])
            correct=self.citation_checks(domain,dossier,calls)
            units=self.cost_checks(domain,dossier,calls)
            totals.append({'domain':domain,'correct_fields':correct,'expected_fields':sum(bool(x) for x in self.expected['companies'][domain].values()),'units':units,'elapsed_seconds':elapsed})
            self.artifacts[domain]={'dossier':dossier,'calls':calls}
            self.save()
        self.artifacts['comparison']={'metric':'local proxy: units per independently correct field','companies':totals,'total_units':sum(x['units'] for x in totals),'correct_fields':sum(x['correct_fields'] for x in totals)}

    def api(self):
        self.reset()
        for path in ['/dossiers','/dossiers/missing.test','/dossiers/missing.test/refresh']:
            self.expect('POST' if path.endswith('refresh') else 'GET',path,401,token=False,code='unauthenticated')
        self.expect('POST','/dossiers',400,{'domain':'x.test'},code='missing_idempotency_key')
        self.expect('POST','/dossiers',400,{'domain':'x.test'},key='',code='missing_idempotency_key')
        self.expect('POST','/dossiers',422,{'domain':'x.test'},key='x'*256,code='validation_failed')
        for raw in (b'{',b'[]',b'null'):
            self.expect('POST','/dossiers',400,raw=raw,key=uuid.uuid4().hex,code='malformed_request')
        for val in (3,False,[],{},None):
            self.expect('POST','/dossiers',400,{'domain':val},key=uuid.uuid4().hex,code='malformed_request')
        self.expect('POST','/dossiers',422,{},key='reuse-failed',code='validation_failed')
        for domain in ('','single','https://x.test','x.test/path','-x.test','x-.test','a'*64+'.test','.'.join(['a'*63]*3+['b'*62])):
            self.expect('POST','/dossiers',422,{'domain':domain},key=uuid.uuid4().hex,code='validation_failed')
        # Read concurrently with sending so an early 413 is not lost when a server
        # closes a connection before urllib finishes uploading the oversized body.
        target=urllib.parse.urlsplit(self.args.service)
        raw=b'{"domain":"x.test","padding":"'+b'x'*(1024*1024)+b'"}'
        with socket.create_connection((target.hostname,target.port),timeout=5) as sock:
            headers=(f'POST /dossiers HTTP/1.1\r\nHost: {target.netloc}\r\nAuthorization: Bearer {self.token}\r\nIdempotency-Key: large\r\nContent-Type: application/json\r\nContent-Length: {len(raw)}\r\nConnection: close\r\n\r\n').encode()
            sock.sendall(headers)
            def upload():
                try: sock.sendall(raw)
                except OSError: pass
            thread=threading.Thread(target=upload)
            thread.start()
            response=b''
            try:
                while True:
                    chunk=sock.recv(65536)
                    if not chunk: break
                    response+=chunk
            except ConnectionResetError: pass
            thread.join(timeout=5)
        status=int(response.split(b' ',2)[1]) if response.startswith(b'HTTP/') else 0
        self.record('G4','body >1MiB rejected 4xx',400<=status<500,status)
        for query in ('limit=0','limit=201','limit=1e9','limit=4.0','limit=%2B4','offset=-1','offset=2.0'):
            self.expect('GET','/dossiers?'+query,422,code='validation_failed')
        for query in ('limit=1','limit=200','offset=0','unknown=yes'):
            self.expect('GET','/dossiers?'+query,200)
        self.expect('POST','/_test/clock',204,{'now':FIXTURE['now']},token=False)
        self.expect('POST','/_test/clock',422,{'now':'2026-02-28T09:00:00Z'},token=False,code='validation_failed')
        self.expect('POST','/_test/clock',422,{'now':'2026-03-02T09:00:00'},token=False,code='validation_failed')
        self.fault('error')
        for domain,key in [('a'*63+'.test','x'*255),('.'.join(['a'*63]*3+['b'*61]),'x'),('www.X.TEST.','reuse-failed')]:
            self.expect('POST','/dossiers',202,{'domain':domain},key=key)
        normalized=self.expect('GET','/dossiers/%20www.X.TEST.%20',200)
        self.record('§4','path normalization',normalized['domain']=='x.test')
        self.terminal('x.test')
        self.expect('POST','/dossiers',409,{'domain':None},key='reuse-failed',code='idempotency_key_reuse')
        for password,status in [('1234567',422),('12345678',201)]:
            self.expect('POST','/auth/signup',status,{'email':'new@example.com','password':password,'display_name':'A'},token=False)
        self.expect('POST','/auth/signup',409,{'email':'new@example.com','password':'12345678','display_name':'A'},token=False,code='email_taken')
        for display,status in [('',422),('a'*100,201),('a'*101,422)]:
            self.expect('POST','/auth/signup',status,{'email':uuid.uuid4().hex+'@example.com','password':'12345678','display_name':display},token=False)
        self.expect('POST','/auth/login',401,{'email':'ada@example.com','password':'incorrect'},token=False,code='unauthenticated')
        self.expect('POST','/auth/signup',422,{'email':'broken','password':'12345678','display_name':'A'},token=False,code='validation_failed')

    def idempotency(self):
        self.reset()
        domain='quillmate.test'
        original,dossier,_=self.build(domain,key='stable')
        before=len(self.calls())
        replay=self.expect('POST','/dossiers',200,{'domain':domain,'ignored':True},key='stable')
        self.record('§7','replay original JSON after build',replay==original)
        self.record('§7','replay no calls',len(self.calls())==before)
        self.expect('POST','/dossiers',409,{'domain':domain.upper()},key='stable',code='idempotency_key_reuse')
        self.expect('POST','/dossiers',409,{'domain':[]},key='stable',code='idempotency_key_reuse')
        bob=self.expect('POST','/auth/login',200,{'email':'bob@example.com','password':'correct horse'},token=False)
        self.expect('POST','/dossiers',200,{'domain':domain.upper()},key='stable',token=bob['token'])
        refresh=self.expect('POST','/dossiers/'+domain+'/refresh',202,raw=b'invalid ignored',key='stable')
        replay=self.expect('POST','/dossiers/'+domain+'/refresh',200,{'anything':[1,2]},key='stable')
        self.record('§7','refresh ignores arbitrary body',replay==refresh)
        after=self.terminal(domain)
        self.record('§8','refresh adds spend',after['spent_units']>dossier['spent_units'])
        self.fault('error')
        self.expect('POST','/dossiers/'+domain+'/refresh',202,key='failure')
        failed=self.terminal(domain)
        self.record('§8','all errors failed preserves fields and researched_at',failed['state']=='failed' and failed['fields']==after['fields'] and failed['researched_at']==after['researched_at'])

    def concurrency(self):
        for same_key in (True,False):
            self.reset()
            def create(i):
                return self.request('POST','/dossiers',{'domain':'corvid-security.test'},key='same' if same_key else str(i))
            with ThreadPoolExecutor(max_workers=20) as pool:
                responses=list(pool.map(create,range(20)))
            self.record('§7/§11','20 concurrent create statuses',sum(x[0]==202 for x in responses)==1 and all(x[0] in (200,202) for x in responses),[x[0] for x in responses])
            self.record('§11','20 concurrent creates one dossier',len({x[1].get('dossier_id') for x in responses})==1)
            if same_key: self.record('§7','20 identical replays same body',all(x[1]==responses[0][1] for x in responses))
            dossier=self.terminal('corvid-security.test')
            self.cost_checks('corvid-security.test',dossier,self.calls())
        before=len(self.calls())
        def mixed(i):
            if i%3==0: return self.request('POST','/auth/login',{'email':'ada@example.com','password':'correct horse'},token=False)
            return self.request('GET','/dossiers' if i%3==1 else '/dossiers/corvid-security.test')
        with ThreadPoolExecutor(max_workers=50) as pool:
            results=list(pool.map(mixed,range(50)))
        self.record('§2/§11/G5','50 mixed requests success under 5s',all(s==200 and elapsed<5 for s,_,elapsed in results),{'statuses':[x[0] for x in results],'max_seconds':max(x[2] for x in results)})
        self.record('§8','read/list/login no provider calls',len(self.calls())==before)

    def export_import(self):
        self.reset()
        original,dossier,_=self.build('quillmate.test',key='persist')
        exported=self.expect('GET','/_test/export',200,token=False,clause='§10')
        old_token=self.token
        self.record('§10','export envelope',exported.get('track')=='dossier' and exported.get('format_version')==1 and isinstance(exported.get('state'),dict))
        self.record('§6','export no plaintext fixture password','correct horse' not in json.dumps(exported))
        duplicate={**FIXTURE,'users':FIXTURE['users']+[FIXTURE['users'][0]]}
        self.expect('POST','/_test/reset',422,duplicate,token=False)
        self.expect('GET','/dossiers/quillmate.test',200,token=old_token)
        self.expect('POST','/_test/reset',204,{'now':FIXTURE['now'],'users':[]},token=False)
        self.expect('GET','/dossiers',401,token=old_token)
        transient=self.expect('POST','/auth/signup',201,{'email':'gone@example.com','password':'12345678','display_name':'Gone'},token=False)
        before=len(self.calls())
        for _ in range(2): self.expect('POST','/_test/import',204,exported,token=False,clause='§10')
        self.record('§10','import no calls',len(self.calls())==before)
        restored=self.expect('GET','/dossiers/quillmate.test',200,token=old_token)
        self.record('§10','import dossier identical',restored==dossier)
        self.expect('GET','/dossiers',401,token=transient['token'])
        self.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)
        replay=self.expect('POST','/dossiers',200,{'domain':'quillmate.test'},key='persist',token=old_token)
        self.record('§10','import preserves replay body',replay==original)
        for invalid in ({},{**exported,'track':'other'},{**exported,'format_version':2},{**exported,'state':{}},{**exported,'state':[]}):
            self.expect('POST','/_test/import',422,invalid,token=False,clause='§10')
            self.record('§10','invalid import atomic',self.request('GET','/dossiers/quillmate.test',token=old_token)[1]==dossier)
        self.artifacts['export_shape']={'track':exported.get('track'),'format_version':exported.get('format_version'),'state_keys':sorted(exported['state'])}

    def cancellation(self):
        for action in ('reset','import'):
            self.reset()
            clean=self.expect('GET','/_test/export',200,token=False)
            self.fault('delay',2)
            self.expect('POST','/dossiers',202,{'domain':'quillmate.test'},key='running')
            time.sleep(.1)
            mid=self.expect('GET','/_test/export',200,token=False)
            mid_token=self.token
            if action=='reset':
                self.expect('POST','/_test/reset',204,FIXTURE,token=False)
                self.token=self.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)['token']
            else: self.expect('POST','/_test/import',204,clean,token=False)
            time.sleep(3)
            self.record('§3/§10/G3',action+' stale build cannot write',self.request('GET','/dossiers')[1]['dossiers']==[])
            before=len(self.calls())
            self.expect('POST','/_test/import',204,mid,token=False)
            self.token=mid_token
            restored=self.expect('GET','/dossiers/quillmate.test',200)
            self.record('§10','mid first build imports failed unknown',restored['state']=='failed' and all(f['status']=='unknown' for f in restored['fields'].values()))
            self.record('§10','mid import no calls',len(self.calls())==before)

    def save(self):
        Path(self.args.out).write_text(json.dumps({'sha':self.args.sha,'checks':self.rows,'artifacts':self.artifacts},indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('service','mock','expected','out','sha'): parser.add_argument('--'+name,required=True)
    parser.add_argument('--sections',default='api,idempotency,concurrency,export_import,cancellation,corpus')
    args=parser.parse_args()
    if len(args.sha)!=40 or any(x not in '0123456789abcdef' for x in args.sha): parser.error('full exact candidate SHA required')
    review=Review(args)
    try:
        for section in args.sections.split(','):
            started=time.monotonic()
            getattr(review,section)()
            review.record('driver',section+' completed',True,{'elapsed_seconds':time.monotonic()-started})
            review.save()
    except Exception as exc:
        review.record('driver','execution interrupted; coverage incomplete',False,type(exc).__name__+': '+str(exc))
        raise
    finally:
        review.save()
    raise SystemExit(0 if all(row['ok'] for row in review.rows) else 1)
