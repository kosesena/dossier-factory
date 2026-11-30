"""UI-only equivalent response path: actual controlled dossier with only executives contested."""
import asyncio,json
from pathlib import Path
from types import SimpleNamespace
from playwright.async_api import async_playwright
from ui_review import UIReview
H=Path(__file__).parent;BASE='http://127.0.0.1:18931'
async def main():
 u=UIReview(SimpleNamespace(service=BASE,out=str(H/'executive-screens'),sha='b6aafe5476ff7286f4f553bdd503f63143dcb491'))
 doc=json.loads((H/'boundary.json').read_text())['artifacts']['executive-only contested']['dossier']
 assert doc['fields']['executives']['status']=='contested' and all(v['status']=='unknown' for k,v in doc['fields'].items() if k!='executives')
 async with async_playwright() as p:
  browser=await p.chromium.launch();page=await browser.new_page();await u.sign_in(page)
  async def route(request):
   if 'text/html' in request.request.headers.get('accept',''):await request.continue_();return
   path=request.request.url.split(BASE)[1].split('?')[0]
   body={'dossiers':[{'domain':doc['domain'],'dossier_id':doc['dossier_id'],'legal_name':None,'state':'ready','researched_at':doc['researched_at'],'spent_units':doc['spent_units']}],'has_more':False} if path=='/dossiers' else doc
   await request.fulfill(status=200,content_type='application/json',body=json.dumps(body))
  await page.route('**/dossiers**',route)
  await page.goto(BASE+'/contested');await page.get_by_test_id('empty-contested').wait_for()
  u.record('executives-only contested excluded from six-field view',await page.get_by_test_id('empty-contested').is_visible())
  await page.goto(BASE+'/dossiers/'+doc['domain']);await page.get_by_test_id('dossier-domain').wait_for()
  card=page.locator('section.card').filter(has=page.get_by_role('heading',name='Executives',exact=True))
  u.record('executive contested status shown', 'Contested' in await card.inner_text())
  u.record('executive candidate has no new testids',await card.locator('[data-testid]').count()==0)
  await page.screenshot(path=str(u.output/'executive-contested.png'),full_page=True)
  await browser.close()
asyncio.run(main())
