"""D2-9: unchanged accepted S3 API -> S4 API, same origin, same open browser/token/retry."""
import asyncio,json,threading,urllib.request,urllib.error
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from types import SimpleNamespace
from playwright.async_api import async_playwright
from http_base import Review
from ui_review import UIReview
from lineage_oracle import Timeline,host
from selection_oracle import timestamp
from temporal_review import canonical

def imported_pages(dossier):
    pages={}
    for field,result in dossier["fields"].items():
        for item in result["candidates"]:
            start=item["true_from"]
            c={k:item[k] for k in ("value","url","excerpt","provider","kind","published_at")}
            c.update(field=field,true_from=start,origin=host(item["url"]))
            if "title" in item:c["title"]=item["title"]
            pages.setdefault(c["url"],dict(url=c["url"],true_from=start,candidates=[]))["candidates"].append(c)
    return list(pages.values())
H=Path(__file__).parent;SHA='b7b0aaeef157b338b7d6df322785da72dab35d55'
OLD='http://127.0.0.1:19036';NEW='http://127.0.0.1:19031';ORIGIN='http://127.0.0.1:19037'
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
    common=dict(mock='http://127.0.0.1:19032',expected=str(H/'expected-epoch0.json'),out=str(H/'browser-upgrade-api.json'),sha=SHA)
    old=Review(SimpleNamespace(service=OLD,**common));new=Review(SimpleNamespace(service=NEW,**common));old.reset()
    server=ThreadingHTTPServer(('127.0.0.1',19037),Proxy);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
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
        u.record('real acceptedS3 import204',status==204)
        upstream=NEW
        await page.get_by_test_id('research-submit').click();await page.get_by_test_id('dossier-domain').wait_for()
        u.record('same open browser remains signed in','Ada' in await page.get_by_test_id('current-user').inner_text())
        u.record('same key/body/token across upgrade',len(calls)==2 and calls[0]==calls[1] and all(c['same_token'] for c in calls),calls)
        u.record('uncertainty cleared',await page.get_by_test_id('research-uncertain').count()==0)
        after=new.request('GET','/dossiers/'+u.args.domain)[1]
        model=Timeline(u.args.domain);model.add(before['researched_at'],imported_pages(before),before['spent_units'])
        for field,expected in model.current.items():
            u.record(field+' upgraded candidates and timestamps',canonical(after['fields'][field])==canonical(expected))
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
