"""C08/C09: public UI, real writes with dropped replies, reversed reads, polling."""
import asyncio,json,time
from pathlib import Path
from types import SimpleNamespace
from playwright.async_api import async_playwright,expect
from ui_review import UIReview
from http_base import Review
H=Path(__file__).parent
SHA='b7b0aaeef157b338b7d6df322785da72dab35d55'
API=SimpleNamespace(service='http://127.0.0.1:19031',mock='http://127.0.0.1:19032',expected=str(H/'expected-epoch0.json'),out=str(H/'ui-api.json'),sha=SHA)
r=Review(API)
args=SimpleNamespace(service=API.service,domain='brightwater-labs.test',out=str(H/'screens'),sha=SHA)

async def main():
    await asyncio.to_thread(r.reset)
    for domain in ('ashgrove-solar.test','brightwater-labs.test','mosaic-freight.test'):
        await asyncio.to_thread(r.build,domain)
    u=UIReview(args)
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True);context=await browser.new_context(viewport={'width':1280,'height':900});page=await context.new_page();page.set_default_timeout(10000)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        await u.sign_in(page);dossier=await u.dossier(page,context,args.domain)
        executive=page.locator('section.card').filter(has=page.get_by_role('heading',name='Executives',exact=True))
        u.record('executives card visible',await executive.is_visible())
        executive_text=await executive.inner_text()
        u.record('executive selected members visible',all(m['name'] in executive_text for m in dossier['fields']['executives']['value'] or []))
        u.record('executive citations visible',all(c['excerpt'] in executive_text for c in dossier['fields']['executives']['citations']))
        u.record('executives has no contract testids',await executive.locator('[data-testid]').count()==0)
        investors=page.locator('section.card').filter(has=page.get_by_role('heading',name='Investors',exact=True))
        u.record('investors card visible',await investors.is_visible())
        investor_text=await investors.inner_text()
        u.record('investor selected members visible',all(m in investor_text for m in dossier['fields']['investors']['value'] or []))
        u.record('investor citations visible',all(c['excerpt'] in investor_text for c in dossier['fields']['investors']['citations']))
        u.record('investors has no contract testids',await investors.locator('[data-testid]').count()==0)
        await u.evidence(page,dossier);await u.list_and_contested(page,context);await u.screenshots(page,args.domain)
        await page.goto(args.service+'/dossiers/'+args.domain+'/evidence');await page.get_by_test_id('evidence-ceo').wait_for()
        executive=page.locator('section.card').filter(has=page.get_by_role('heading',name='Executives',exact=True))
        text=await executive.inner_text()
        u.record('all executive evidence candidates visible',all(c['value'] in text and c['excerpt'] in text for c in dossier['fields']['executives']['candidates']))
        u.record('executive evidence no contract testids',await executive.locator('[data-testid]').count()==0)
        investors=page.locator('section.card').filter(has=page.get_by_role('heading',name='Investors',exact=True))
        text=await investors.inner_text()
        u.record('all investor candidates origins excerpts visible',all(c['value'] in text and c['excerpt'] in text and c['origin'] in text for c in dossier['fields']['investors']['candidates']))
        u.record('investor evidence no contract testids',await investors.locator('[data-testid]').count()==0)
        # Tablet screenshots and actual layout geometry, so the brief is judged visually.
        await page.set_viewport_size({'width':768,'height':900})
        layouts={}
        for name,path in [('login','/login'),('signup','/signup'),('list','/'),('dossier','/dossiers/'+args.domain),('evidence','/dossiers/'+args.domain+'/evidence'),('contested','/contested')]:
            await page.goto(args.service+path);await page.wait_for_timeout(350)
            await page.screenshot(path=str(u.output/(name+'-768.png')),full_page=True)
            layouts[name]=await page.locator('.bento > .card').evaluate_all('(xs)=>xs.map(x=>({x:x.getBoundingClientRect().x,y:x.getBoundingClientRect().y,width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height}))')
        (u.output/'tablet-layouts.json').write_text(json.dumps(layouts,indent=2))
        await page.set_viewport_size({'width':1280,'height':900})
        # Refused research and recovery through actual API validation.
        await page.goto(args.service+'/');await page.get_by_test_id('research-domain').fill('https://invalid.test')
        await page.get_by_test_id('research-submit').click();await page.get_by_test_id('research-error').wait_for()
        u.record('refused research is error not uncertain',await page.get_by_test_id('research-uncertain').count()==0)
        await page.screenshot(path=str(u.output/'research-refused.png'),full_page=True)
        before=len(r.calls());await u.lost_response(page,'windrush-bakery.test')
        new=await asyncio.to_thread(r.terminal,'windrush-bakery.test')
        after=r.calls()[before:];u.record('lost create only one build',sum(c['method']=='search' and c['query']=='windrush-bakery.test' and c['status']==200 for c in after)==1)
        await page.goto(args.service+'/dossiers/'+args.domain);await page.get_by_test_id('dossier-state').wait_for()
        old=await u.json(context,'/dossiers/'+args.domain)
        await u.lost_response(page,args.domain,refresh=True);new=await asyncio.to_thread(r.terminal,args.domain)
        u.record('lost refresh one build cost',new['spent_units']-old['spent_units']<=80)
        await u.reversed_reads(page,args.domain,old,new)
        # Reversed polling responses: hold first building read, later terminal wins.
        old_build={**old,'state':'building'};n=0;second=asyncio.Event()
        async def poll_route(route):
            nonlocal n
            if route.request.method!='GET' or 'text/html' in route.request.headers.get('accept',''):
                await route.continue_();return
            n+=1
            if n==1:body=old_build
            elif n==2:await asyncio.wait_for(second.wait(),8);await asyncio.sleep(.2);body=old_build
            else:body=new;second.set()
            await route.fulfill(status=200,content_type='application/json',body=json.dumps(body))
        await page.route('**/dossiers/'+args.domain,poll_route);await page.goto(args.service+'/dossiers/'+args.domain)
        await asyncio.wait_for(second.wait(),10);await page.wait_for_timeout(500)
        u.record('poll latest-read wins',await page.get_by_test_id('dossier-state').inner_text()=='ready' and await page.get_by_test_id('dossier-spent').get_attribute('data-units')==str(new['spent_units']))
        await page.unroute('**/dossiers/'+args.domain,poll_route)
        await asyncio.to_thread(r.fault,'delay',1.5)
        await page.goto(args.service+'/dossiers/'+args.domain);await page.get_by_test_id('dossier-refresh').wait_for()
        async def refresh():
            async with page.expect_response(lambda x:x.request.method=='POST' and x.url.endswith('/refresh')):
                await page.get_by_test_id('dossier-refresh').click()
            await expect(page.get_by_test_id('dossier-state')).to_have_text('building')
        await u.poll_interval(page,args.domain,refresh)
        await asyncio.to_thread(r.terminal,args.domain,30)
        await asyncio.to_thread(r.fault,'error');await page.get_by_test_id('dossier-refresh').click()
        await asyncio.to_thread(r.terminal,args.domain,30);await page.wait_for_timeout(1700)
        u.record('failed state shown',await page.get_by_test_id('dossier-state').inner_text()=='failed')
        await page.screenshot(path=str(u.output/'failed.png'),full_page=True)
        await page.goto(args.service+'/dossiers/no-such.test');await page.get_by_test_id('dossier-not-found').wait_for()
        u.record('not found hides fields',await page.get_by_test_id('field-ceo').count()==0)
        await page.get_by_test_id('logout-button').click();await page.get_by_test_id('login-email').wait_for()
        await page.get_by_test_id('login-email').fill('ada@example.com');await page.get_by_test_id('login-password').fill('bad')
        await page.get_by_test_id('login-submit').click();await page.get_by_test_id('auth-error').wait_for()
        u.record('login error visible',bool(await page.get_by_test_id('auth-error').inner_text()))
        u.record('no unhandled script errors',not errors,errors)
        await browser.close()
    r.save()
asyncio.run(main())
