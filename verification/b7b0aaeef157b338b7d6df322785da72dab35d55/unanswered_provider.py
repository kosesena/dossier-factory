"""Controlled HTTP provider: accepts each call, holds it31s, then closes unanswered."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,time
calls=[]
class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  data=json.dumps(calls).encode();self.send_response(200);self.end_headers();self.wfile.write(data)
 def do_POST(self):
  self.rfile.read(int(self.headers.get('Content-Length','0')))
  calls.append({'path':self.path,'at':time.monotonic(),'cost':25 if self.path.endswith('/agents/runs') else 1})
  time.sleep(31);self.close_connection=True
class S(ThreadingHTTPServer):request_queue_size=128
S(('0.0.0.0',8080),H).serve_forever()
