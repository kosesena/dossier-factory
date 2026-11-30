"""Local test-only HTTP provider proxy: record wire arguments and answer timestamps.

Run beside the shipped mock, never in the submission. No API/user traffic is proxied.
Only a local mock upstream is accepted. Audit records omit credentials/headers.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

records=[]; lock=threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_): pass
    def answer(self,status,data,retry_after=None):
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        if retry_after is not None:self.send_header('Retry-After',retry_after)
        self.send_header('Content-Length',str(len(data)))
        self.end_headers(); self.wfile.write(data)
    def do_GET(self): self.handle_request()
    def do_POST(self): self.handle_request()
    def do_DELETE(self): self.handle_request()
    def handle_request(self):
        if self.path=='/_audit/log':
            with lock: data=json.dumps({'calls':records}).encode()
            self.answer(200,data); return
        if self.path=='/_audit/reset':
            with lock: records.clear()
            self.answer(200,b'{}'); return
        if not self.path.startswith(('/nimble/','/tavily/','/kernel/','/browserbase/')):
            self.answer(404,b'{}'); return
        body=self.rfile.read(int(self.headers.get('Content-Length','0')))
        try: parsed=json.loads(body) if body else None
        except ValueError: parsed=None
        started=time.monotonic()
        # Forward the test dummy credential only; never record headers.
        headers={k:v for k,v in self.headers.items() if k.lower() not in ('host','content-length','connection')}
        req=urllib.request.Request(self.server.upstream+self.path,data=body or None,method=self.command,headers=headers)
        retry_after=None
        try:
            try: response=urllib.request.urlopen(req,timeout=65)
            except urllib.error.HTTPError as exc: response=exc
            with response:
                data=response.read(); status=response.status; retry_after=response.headers.get('Retry-After')
        except OSError as exc:
            data=json.dumps({'proxy_error':type(exc).__name__}).encode();status=502
        finished=time.monotonic()
        row={'provider':self.path.split('/')[1],'path':self.path,'method':self.command,
             'body':parsed,'started':started,'answered':finished,'status':status,'retry_after':retry_after}
        if status==200 and (self.path.endswith('/search') or self.path.endswith('/result')):
            def urls(value):
                if isinstance(value,dict):
                    return [u for v in value.values() for u in urls(v)]
                if isinstance(value,list):return [u for v in value for u in urls(v)]
                return [value] if isinstance(value,str) and value.startswith(('https://','http://')) and not any(c.isspace() for c in value) else []
            try:row['returned_urls']=sorted(set(urls(json.loads(data))))
            except ValueError:row['returned_urls']=[]
        if self.path.endswith('/extract') and status==200 and parsed and parsed.get('render') is True:
            try:
                payload=json.loads(data)
                row['browser_texts']=[{'url':payload.get('url',parsed.get('url')),'text':text}
                                      for text in dict.fromkeys(payload.get('data',{}).values()) if isinstance(text,str)]
            except (ValueError,AttributeError,TypeError):row['browser_texts']=[]
        with lock: records.append(row)
        self.answer(status,data,retry_after)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--upstream',default='http://web:8080');parser.add_argument('--port',type=int,default=8080)
    args=parser.parse_args();host=urlsplit(args.upstream).hostname
    if host not in ('web','sampleweb','holdbackweb','127.0.0.1','localhost','host.docker.internal'):
        parser.error('Only an explicit local test mock upstream is allowed')
    # Reviewer instrumentation must accept a full burst before worker threads run.
    ThreadingHTTPServer.request_queue_size=128
    server=ThreadingHTTPServer(('0.0.0.0',args.port),Handler);server.upstream=args.upstream
    server.serve_forever()
