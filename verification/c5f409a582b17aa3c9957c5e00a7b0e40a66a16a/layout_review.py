"""Independent D2-12 geometry/content matrix; no builder checker imported."""
import asyncio,json
from pathlib import Path
from types import SimpleNamespace
from playwright.async_api import async_playwright
from http_base import Review
from ui_review import UIReview
H=Path(__file__).parent;SHA='c5f409a582b17aa3c9957c5e00a7b0e40a66a16a';BASE='http://127.0.0.1:19031'
r=Review(SimpleNamespace(service=BASE,mock='http://127.0.0.1:19032',expected=str(H/'expected-epoch0.json'),out=str(H/'layout-api.json'),sha=SHA))
WIDTHS=[375,599,600,601,768,960,961,1023,1280,1366]
geometry="""()=>{
 const visible=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'};
 const cards=[...document.querySelectorAll('.bento > .card,.list > .card')].filter(visible).map(e=>{const r=e.getBoundingClientRect();return{x:r.x,y:r.y,width:r.width,height:r.height}});
 const columns=[];for(const c of cards)if(!columns.some(x=>Math.abs(x-c.x)<2))columns.push(c.x);
 const clipped=[...document.querySelectorAll('main .card,main .chip,main blockquote,main a,main input,main button,main .value,main .candidate-value')].filter(visible).filter(e=>{const r=e.getBoundingClientRect();return r.left<-.5||r.right>innerWidth+.5||e.scrollWidth>e.clientWidth+2}).map(e=>({tag:e.tagName,testid:e.dataset.testid||'',class:e.className}));
 return{cards,columns,scroll:document.documentElement.scrollWidth,width:innerWidth,clipped};
}"""
async def main():
 await asyncio.to_thread(r.reset)
 for domain in ('ashgrove-solar.test','brightwater-labs.test','mosaic-freight.test'):await asyncio.to_thread(r.build,domain)
 u=UIReview(SimpleNamespace(service=BASE,domain='brightwater-labs.test',out=str(H/'layout-screens'),sha=SHA));matrix={}
 async with async_playwright() as p:
  browser=await p.chromium.launch(headless=True);context=await browser.new_context();page=await context.new_page();page.set_default_timeout(10000);await u.sign_in(page)
  async def screen(name,path,ready):
   for width in WIDTHS:
    await page.set_viewport_size({'width':width,'height':900});await page.goto(BASE+path);await page.get_by_test_id(ready).first.wait_for();await page.wait_for_timeout(150)
    got=await page.evaluate(geometry);matrix[f'{name}/{width}']=got;count=len(got['columns'])
    u.record(f'{name}/{width} columns',count==1 if width<=599 else count==2 if width<=1023 else count>=2,got)
    u.record(f'{name}/{width} no overflow/clipping',got['scroll']<=width and not got['clipped'],got['clipped'])
    u.record(f'{name}/{width} required ready marker visible',await page.get_by_test_id(ready).first.is_visible())
    if width in (375,768,1280):await page.screenshot(path=str(u.output/f'{name}-{width}.png'),full_page=True)
  for name,path,ready in [('login','/login','login-submit'),('signup','/signup','signup-submit'),('list','/','research-submit'),('dossier','/dossiers/brightwater-labs.test','field-ceo'),('evidence','/dossiers/brightwater-labs.test/evidence','evidence-ceo'),('contested','/contested','contested-list'),('not-found','/dossiers/no-such.test','dossier-not-found'),('evidence-not-found','/dossiers/no-such.test/evidence','dossier-not-found')]:await screen(name,path,ready)
  # Old stylesheet alone must defeat the passing new768px login control.
  await page.set_viewport_size({'width':768,'height':900});await page.goto(BASE+'/login');await page.get_by_test_id('login-submit').wait_for();before=await page.evaluate(geometry)
  async def oldstyle(route):await route.fulfill(status=200,content_type='text/css',body=(H/'old-r3-styles.css').read_text())
  await page.route('**/styles.css',oldstyle);await page.goto(BASE+'/login');await page.get_by_test_id('login-submit').wait_for();after=await page.evaluate(geometry)
  u.record('old-CSS sensitivity after passing control',len(before['columns'])==2 and len(after['columns'])==1,{'before':before,'fault':after});await page.screenshot(path=str(u.output/'old-css-login-768.png'),full_page=True);await page.unroute('**/styles.css',oldstyle)
  await asyncio.to_thread(r.fault,'error');r.expect('POST','/dossiers/brightwater-labs.test/refresh',202,key='layout-failed');await asyncio.to_thread(r.terminal,'brightwater-labs.test')
  await screen('failed','/dossiers/brightwater-labs.test','dossier-state')
  await asyncio.to_thread(r.reset)
  # Reset invalidates browser token; sign in again in the same context.
  await u.sign_in(page)
  await screen('empty-list','/','research-submit');await screen('empty-contested','/contested','empty-contested')
  await browser.close()
 (H/'layout-matrix.json').write_text(json.dumps(matrix,indent=2));r.save()
asyncio.run(main())
