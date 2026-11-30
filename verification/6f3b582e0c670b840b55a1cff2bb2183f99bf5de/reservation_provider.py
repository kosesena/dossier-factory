"""Reviewer-only arrival barrier. No service/auth traffic, credentials, or tokens logged."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,threading,time,urllib.request,urllib.error
lock=threading.Lock();rows=[];config={'mode':'pass'};counts={}
def price(path):
    if path.endswith('/agents/runs'):return 25
    if path.endswith('/extract'):return 3
    if path.endswith('/search'):return 1
    return 0
class H(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def answer(self,status,data):
        self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers()
        try:self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError):pass
    def do_GET(self):self.handle_call()
    def do_POST(self):self.handle_call()
    def handle_call(self):
        body=self.rfile.read(int(self.headers.get('Content-Length','0')))
        if self.path=='/_barrier/log':
            with lock:data=json.dumps(rows).encode()
            return self.answer(200,data)
        if self.path=='/_barrier/config':
            with lock:config.clear();config.update(json.loads(body));rows.clear();counts.clear()
            return self.answer(200,b'{}')
        if not self.path.startswith('/nimble/'):return self.answer(404,b'{}')
        parsed=json.loads(body) if body else None
        key=(self.path,json.dumps(parsed,sort_keys=True));cost=price(self.path)
        with lock:
            mode=config['mode'];counts[key]=counts.get(key,0)+1;n=counts[key]
            row={'path':self.path,'body':parsed,'cost':cost,'started':time.monotonic(),'answered':None,'status':None,'attempt':n}
            rows.append(row)
        refuse=500 if mode=='error' else (429 if mode=='429_hold' and n==1 else None)
        hold=(mode in ('hold','429_hold') and not refuse) or (mode=='hold_extract' and cost==3)
        if hold:
            time.sleep(20);self.close_connection=True;return
        if refuse:status=refuse;data=b'{"error":"controlled refusal"}'
        else:
            headers={k:v for k,v in self.headers.items() if k.lower() not in ('host','content-length','connection')}
            req=urllib.request.Request('http://standingweb:8080'+self.path,data=body or None,method=self.command,headers=headers)
            try:response=urllib.request.urlopen(req,timeout=10)
            except urllib.error.HTTPError as e:response=e
            with response:status=response.status;data=response.read()
        with lock:row.update(answered=time.monotonic(),status=status)
        self.answer(status,data)
class S(ThreadingHTTPServer):request_queue_size=128;daemon_threads=True
S(('0.0.0.0',8080),H).serve_forever()
