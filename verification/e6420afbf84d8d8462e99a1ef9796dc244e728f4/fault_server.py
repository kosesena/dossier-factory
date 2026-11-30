"""Controlled local provider endpoint: each request is answered HTTP 500 in .9 seconds."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time

records=[]
lock=threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        data=json.dumps({'calls':records} if self.path=='/log' else {'status':'ok'}).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length','0')))
        started=time.monotonic()
        time.sleep(.9)
        data=b'{"error":"controlled provider failure"}'
        self.send_response(500)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        with lock: records.append({'path':self.path,'status':500,'elapsed_seconds':time.monotonic()-started,'cost':0})

ThreadingHTTPServer(('0.0.0.0',8080),Handler).serve_forever()
