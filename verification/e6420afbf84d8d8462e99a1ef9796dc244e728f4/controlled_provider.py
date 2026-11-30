"""Local Nimble-shaped provider for the frozen sole-evidence fixture.

Wire shapes follow kickoff mockweb/nimble.py. No network requests made.
"""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,threading,time
DOMAIN='evidence-lab.test';URL='https://evidence-lab.test/team'
TEXT='Evidence Lab CEO: Dana Ruiz.';FUNDING='Evidence Lab raised $12M.'
FIELDS=['legal_name','hq_city','ceo','founded_year','headcount_range','funding_total']
state={'mode':'base','funding_url':'https://evidence-lab.test/funding','snippet':TEXT,'extract_text':TEXT,'delay':.95,'extract_refuse':False,'refusals':0,'counts':{},'calls':[]};lock=threading.Lock()
def run(status):
    return {'id':'run1','web_search_agent_id':'agent-test','status':status,'is_active':status=='queued','effort':'low','interaction_id':'run1','prompt':DOMAIN,'created_at':'2026-01-01T00:00:00Z','completed_at':None if status=='queued' else '2026-01-01T00:00:00Z'}
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,status,value):
        data=json.dumps(value).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path=='/_mock/log':self.send(200,{'calls':state['calls']});return
        if 'templates' in self.path:self.send(200,{'items':[],'total':0,'offset':0,'limit':0});return
        if '/runs/run1' not in self.path:self.send(200,{'status':'ok'});return
        start=time.monotonic();time.sleep(state['delay'])
        if self.path.endswith('/result'):
            citation={'url':state['funding_url'],'title':'Funding','excerpts':[FUNDING]}
            value={'run':run('completed'),'output':{'type':'json','content':{f:12000000 if f=='funding_total' else None for f in FIELDS},'trust':{'confidence':'high','reasoning':'','claims':[{'path':'$.funding_total','confidence':'high','reasoning':'','citations':[citation]}],'sources':[{'url':citation['url'],'title':'Funding','type':'primary'}]}}}
        else:value=run('completed')
        self.send(200,value)
        with lock:state['calls'].append({'path':self.path,'status':200,'seconds':time.monotonic()-start,'cost':0})
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
        if self.path=='/configure':
            with lock:state.update(refusals=body['refusals'],delay=body.get('delay',.95),extract_refuse=body.get('extract_refuse',False),snippet=body.get('snippet',TEXT),extract_text=body.get('extract_text',TEXT),mode=body.get('mode','base'),funding_url=body.get('funding_url','https://evidence-lab.test/funding'),counts={},calls=[])
            self.send(200,{'ok':True});return
        key=self.path+json.dumps(body,sort_keys=True)
        with lock:state['counts'][key]=state['counts'].get(key,0)+1;attempt=state['counts'][key];refused=attempt<=state['refusals']
        start=time.monotonic();time.sleep(state['delay'])
        cost=0;served=[]
        if refused or (state['extract_refuse'] and self.path.endswith('/extract')):status=429;value={'error':{'code':'rate_limited','message':'controlled refusal'}}
        elif self.path.endswith('/search'):
            status=200;cost=1;query=body.get('query','')
            found=query!=DOMAIN and 'chief executive' in query
            snippet=state['snippet']
            if state['mode']=='repeated':
                found=query==DOMAIN or found
                if query==DOMAIN:snippet='Company information unavailable.'
            elif state['mode'] in ('first','research'):
                found=query==DOMAIN
            results=[{'title':'Team','url':URL,'description':snippet,'content':'','metadata':{'position':1,'entity_type':'OrganicResult','country':'US','locale':'en'}}] if found else []
            value={'request_id':'search','total_results':len(results),'results':results}
            served=[{'url':URL,'text':snippet}] if found else []
        elif self.path.endswith('/extract'):
            status=200;cost=1;value={'task_id':'extract','url':body['url'],'metadata':{},'status':'success','status_code':200,'data':{f:state['extract_text'] for f in body.get('formats',['markdown'])}}
            served=[{'url':URL,'text':state['extract_text']}]
        elif self.path.endswith('/agents/runs'):
            status=200;cost=25;value=run('queued');served=[{'url':state['funding_url'],'text':FUNDING}]
        else:status=404;value={'error':'unknown route'}
        self.send(status,value)
        with lock:state['calls'].append({'path':self.path,'query':body.get('query',body.get('input')),'attempt':attempt,'status':status,'seconds':time.monotonic()-start,'cost':cost,'served':served})
ThreadingHTTPServer(('0.0.0.0',8080),Handler).serve_forever()
