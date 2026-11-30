"""D2-9: unchanged S1 API -> S2 API, same origin, same open browser/token/retry."""
import asyncio,json,threading,urllib.request,urllib.error
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from types import SimpleNamespace
from playwright.async_api import async_playwright
from http_base import Review
from ui_review import UIReview
from upgrade_review import imported_candidates
from selection_oracle import select
H=Path(__file__).parent;SHA='5b760f1c1bfafd804f77ca4b32861a322263be43'
OLD='http://127.0.0.1:18824';NEW='http://127.0.0.1:18821';ORIGIN='http://127.0.0.1:18825'
upstream=OLD
class Proxy(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):self.forward()
    def do_POST(self):self.forward()
    def forward(self):
        target=NEW if self.path.startswith('/static/') or 'text/html' in self.headers.get('Accept','') else upstream
        body=self.rfile.read(int(self.headers.get('Content-Length','0')))
        headers={k:v for k,v in self.headers.items() if k.lower() not in ('host','connection','content-length')}
        req=urllib.request.Request(target+self.path,data=body or None,headers=headers,method=self.command)
        try:response=urllib.request.urlopen(req,timeout=15)
        except urllib.error.HTTPError as e:response=e
        with response:
            data=response.read();self.send_response(response.status)
            for k,v in response.headers.items():
                if k.lower() not in ('content-length','connection','transfer-encoding','content-encoding'):self.send_header(k,v)
            self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)

async def main():
    global upstream
    common=dict(mock='http://127.0.0.1:18822',expected=str(H/'expected-epoch0.json'),out=str(H/'browser-upgrade-api.json'),sha=SHA)
    old=Review(SimpleNamespace(service=OLD,**common));new=Review(SimpleNamespace(service=NEW,**common));old.reset()
    server=ThreadingHTTPServer(('127.0.0.1',18825),Proxy);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    u=UIReview(SimpleNamespace(service=ORIGIN,domain='brightwater-labs.test',out=str(H/'upgrade-screens'),sha=SHA))
    try:
      async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True);context=await browser.new_context();page=await context.new_page();page.set_default_timeout(10000)
        await u.sign_in(page);old.token=new.token=u.token
        calls=[];first=True;original=None
        async def lost(route):
            nonlocal first,original
            if route.request.method!='POST':await route.continue_();return
            calls.append({'key':route.request.headers.get('idempotency-key'),'body':route.request.post_data,'same_token':route.request.headers.get('authorization')=='Bearer '+u.token})
            response=await route.fetch();body=await response.json()
            if first:first=False;original=body;await route.abort('failed')
            else:
                u.record('upgrade retry original body',body==original)
                await route.fulfill(response=response)
        await page.route('**/dossiers',lost)
        await page.get_by_test_id('research-domain').fill(u.args.domain);await page.get_by_test_id('research-submit').click()
        await page.get_by_test_id('research-uncertain').wait_for()
        before=await asyncio.to_thread(old.terminal,u.args.domain)
        exported=old.request('GET','/_test/export',token=False)[1]
        logged=len(old.calls());status,_,_=new.request('POST','/_test/import',exported,token=False)
        u.record('real acceptedS1 import204',status==204)
        upstream=NEW
        await page.get_by_test_id('research-submit').click();await page.get_by_test_id('dossier-domain').wait_for()
        u.record('same open browser remains signed in','Ada' in await page.get_by_test_id('current-user').inner_text())
        u.record('same key/body/token across upgrade',len(calls)==2 and calls[0]==calls[1] and all(c['same_token'] for c in calls),calls)
        u.record('uncertainty cleared',await page.get_by_test_id('research-uncertain').count()==0)
        after=new.request('GET','/dossiers/'+u.args.domain)[1]
        for field,previous in before['fields'].items():
            expected=select(imported_candidates(previous,before['researched_at']))
            u.record(field+' upgraded candidates match first stored citations',after['fields'][field]==expected)
        u.record('no provider work after import/retry',len(new.calls())==logged)
        await page.screenshot(path=str(u.output/'upgraded.png'),full_page=True)
        u.record('one old build only',sum(c['method']=='search' and c['query']==u.args.domain and c['status']==200 for c in old.calls())==1)
        # Next ready build replaces imported null-kind candidates.
        await page.get_by_test_id('dossier-refresh').click();fresh=await asyncio.to_thread(new.terminal,u.args.domain)
        u.record('next build replaces imported candidates',all(c['kind'] is not None for f in fresh['fields'].values() for c in f['candidates']))
        new.artifacts={'old_dossier':before,'imported_dossier':after,'new_dossier':fresh,'original_response':original};new.save()
        await browser.close()
    finally:server.shutdown();server.server_close();thread.join(timeout=3)
asyncio.run(main())
