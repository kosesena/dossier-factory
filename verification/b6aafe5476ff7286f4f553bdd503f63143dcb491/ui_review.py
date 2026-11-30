"""Public-UI contract and screenshot driver; Playwright, exact candidate only.

Requires a prepared local stage2 service with sample dossiers and a seeded Ada account.
Credentials/tokens stay in memory. Screenshots/results contain only fictional sample data.
Run-race and upgrade adapters use the same intercepted public requests, never app internals.
"""
import argparse
import asyncio
import json
from pathlib import Path
from urllib.parse import quote
from playwright.async_api import async_playwright
from selection_oracle import FIELDS

class UIReview:
    def __init__(self,args):self.args=args;self.rows=[];self.token=None;self.output=Path(args.out);self.output.mkdir(parents=True,exist_ok=True)
    def record(self,label,ok,detail=None):
        self.rows.append({'check':label,'ok':bool(ok),'detail':detail})
        (self.output/'ui-results.json').write_text(json.dumps({'sha':self.args.sha,'checks':self.rows},indent=2))
    async def json(self,context,path):
        response=await context.request.get(self.args.service+path,headers={'Authorization':'Bearer '+self.token})
        assert response.status==200,(path,response.status)
        return await response.json()
    async def sign_in(self,page):
        await page.goto(self.args.service+'/login')
        await page.get_by_test_id('login-email').fill('ada@example.com')
        await page.get_by_test_id('login-password').fill('correct horse')
        completed=asyncio.Event()
        async def capture(route):
            response=await route.fetch();value=await response.json();self.token=value.get('token')
            await route.fulfill(response=response)
            completed.set()
        await page.route('**/auth/login',capture)
        await page.get_by_test_id('login-submit').click()
        await asyncio.wait_for(completed.wait(),10)
        await page.get_by_test_id('current-user').first.wait_for()
        await page.unroute('**/auth/login',capture)
        self.record('login/current-user Ada','Ada' in await page.get_by_test_id('current-user').first.inner_text())
    async def dossier(self,page,context,domain):
        dossier=await self.json(context,'/dossiers/'+quote(domain))
        await page.goto(self.args.service+'/dossiers/'+quote(domain))
        await page.get_by_test_id('dossier-domain').wait_for()
        self.record('normalized domain',await page.get_by_test_id('dossier-domain').inner_text()==domain)
        self.record('state',await page.get_by_test_id('dossier-state').inner_text()==dossier['state'])
        self.record('spent data-units',await page.get_by_test_id('dossier-spent').get_attribute('data-units')==str(dossier['spent_units']))
        order=await page.locator('[data-testid]').evaluate_all('(els)=>els.map(e=>e.dataset.testid).filter(x=>'+json.dumps(['field-'+f for f in FIELDS])+'.includes(x))')
        self.record('six field order',order==['field-'+f for f in FIELDS],order)
        for field in FIELDS:
            f=dossier['fields'][field];card=page.get_by_test_id('field-'+field)
            self.record(field+' status',await card.get_attribute('data-status')==f['status'])
            val=page.get_by_test_id('field-value-'+field)
            self.record(field+' value presence',await val.count()==int(f['value'] is not None))
            if f['value'] is not None:self.record(field+' data-value',await val.get_attribute('data-value')==str(f['value']))
            self.record(field+' contested marker',await page.get_by_test_id('field-contested-'+field).count()==int(f['status']=='contested'))
            self.record(field+' citation container',await page.get_by_test_id('field-citations-'+field).count()==1)
            for n,c in enumerate(f['citations'],1):
                item=page.get_by_test_id(f'citation-{field}-{n}')
                self.record(field+f' citation {n}',c['excerpt'] in await item.inner_text() and await item.get_attribute('data-provider')==c['provider'] and await item.locator('a').first.get_attribute('href')==c['url'])
        return dossier
    async def evidence(self,page,dossier):
        await page.goto(self.args.service+'/dossiers/'+dossier['domain']+'/evidence')
        for field in FIELDS:
            candidates=dossier['fields'][field]['candidates']
            container=page.get_by_test_id('evidence-'+field);await container.wait_for()
            self.record(field+' empty evidence',await page.get_by_test_id('evidence-empty-'+field).count()==int(not candidates))
            for n,c in enumerate(candidates,1):
                item=page.get_by_test_id(f'candidate-{field}-{n}')
                attrs={'data-value':str(c['value']),'data-provider':c['provider'],
                       'data-url':c['url'],'data-published-at':c['published_at'] or '', 'data-selected':str(c['selected']).lower()}
                if c['kind'] is not None:attrs['data-kind']=c['kind']
                for key,value in attrs.items():self.record(f'{field}/{n} {key}',await item.get_attribute(key)==value)
                self.record(f'{field}/{n} excerpt',c['excerpt'] in await item.inner_text())
    async def screenshots(self,page,domain):
        routes={'list':'/','dossier':'/dossiers/'+domain,'evidence':'/dossiers/'+domain+'/evidence','contested':'/contested','login':'/login','signup':'/signup'}
        for width in (1280,375):
            await page.set_viewport_size({'width':width,'height':900})
            for name,route in routes.items():
                await page.goto(self.args.service+route)
                ready={'list':'research-domain','dossier':'dossier-domain','evidence':'evidence-legal_name','contested':'current-user','login':'login-email','signup':'signup-email'}[name]
                await page.get_by_test_id(ready).first.wait_for()
                await page.wait_for_timeout(150)
                await page.screenshot(path=str(self.output/f'{name}-{width}.png'),full_page=True)
                metrics=await page.evaluate('''() => ({scroll:document.documentElement.scrollWidth,width:innerWidth,
                    background:getComputedStyle(document.body).backgroundColor,
                    external:[...document.querySelectorAll('script[src],link[rel=stylesheet],img[src]')].map(e=>e.src||e.href).filter(u=>new URL(u,location.href).origin!==location.origin)})''')
                self.record(f'{name}/{width} no horizontal scroll',metrics['scroll']<=metrics['width'],metrics)
                self.record(f'{name}/{width} local assets',not metrics['external'])
                user=page.get_by_test_id('current-user')
                self.record(f'{name}/{width} current user',await user.count()>0 and 'Ada' in await user.first.inner_text())
    async def lost_response(self,page,domain,refresh=False):
        endpoint='/dossiers/'+domain+'/refresh' if refresh else '/dossiers'
        calls=[];first=True
        async def intercept(route):
            nonlocal first
            if route.request.method!='POST':await route.continue_();return
            calls.append({'key':route.request.headers.get('idempotency-key'),'body':route.request.post_data})
            response=await route.fetch()
            if first:first=False;await route.abort('failed')
            else:await route.fulfill(response=response)
        await page.route('**'+endpoint,intercept)
        prefix='refresh' if refresh else 'research'
        if not refresh:
            await page.goto(self.args.service+'/');await page.get_by_test_id('research-domain').fill(domain)
        button=page.get_by_test_id('dossier-refresh' if refresh else 'research-submit')
        await button.click();await page.get_by_test_id(prefix+'-uncertain').wait_for()
        self.record(prefix+' lost is uncertain',bool((await page.get_by_test_id(prefix+'-uncertain').inner_text()).strip()) and await page.get_by_test_id(prefix+'-error').count()==0)
        await button.click();await page.get_by_test_id(prefix+'-uncertain').wait_for(state='detached')
        await page.get_by_test_id('dossier-domain').wait_for()
        self.record(prefix+' identical retry key/body',len(calls)==2 and calls[0]==calls[1] and bool(calls[0]['key']),calls)
        self.record(prefix+' uncertainty cleared',await page.get_by_test_id(prefix+'-uncertain').count()==0 and await page.get_by_test_id(prefix+'-error').count()==0)
        await page.unroute('**'+endpoint,intercept)

    async def reversed_reads(self,page,domain,old_dossier,new_dossier):
        """Bodies must be actual saved API reads before/after a controlled refresh."""
        first_waiting=asyncio.Event();second_sent=asyncio.Event();count=0
        async def intercept(route):
            nonlocal count
            if route.request.method!='GET' or 'text/html' in route.request.headers.get('accept',''):
                await route.continue_();return
            count+=1
            if count==1:
                first_waiting.set();await asyncio.wait_for(second_sent.wait(),10)
                await asyncio.sleep(.15);body=old_dossier
            else:
                body=new_dossier;second_sent.set()
            await route.fulfill(status=200,content_type='application/json',body=json.dumps(body))
        await page.route('**/dossiers/'+domain,intercept)
        await page.get_by_test_id('dossier-reload').click()
        await asyncio.wait_for(first_waiting.wait(),10)
        await page.get_by_test_id('dossier-reload').click()
        await asyncio.wait_for(second_sent.wait(),10)
        await page.wait_for_timeout(400)
        self.record('latest read wins spent marker',await page.get_by_test_id('dossier-spent').get_attribute('data-units')==str(new_dossier['spent_units']))
        self.record('latest read wins state',await page.get_by_test_id('dossier-state').inner_text()==new_dossier['state'])
        await page.unroute('**/dossiers/'+domain,intercept)

    async def list_and_contested(self,page,context):
        summaries=[];offset=0
        while True:
            batch=await self.json(context,f'/dossiers?limit=200&offset={offset}');summaries.extend(batch['dossiers'])
            if not batch['has_more']:break
            offset+=200
            if offset>1000:raise AssertionError('Controlled UI workload exceeded1000 dossiers')
        await page.goto(self.args.service+'/')
        await page.get_by_test_id('dossier-search').wait_for()
        domains=[x['domain'] for x in summaries]
        for item in summaries:
            locator=page.get_by_test_id('dossier-item-'+item['domain'])
            await locator.wait_for()
            self.record(item['domain']+' list state',await locator.get_attribute('data-state')==item['state'])
            self.record(item['domain']+' list selected name',item['domain'] in await locator.inner_text() and (item['legal_name'] is None or item['legal_name'] in await locator.inner_text()))
        if domains:
            actual=await page.get_by_test_id('dossier-list').locator('[data-testid^="dossier-item-"]').evaluate_all('(els)=>els.map(e=>e.dataset.testid.slice(13))')
            self.record('list domain order',actual==sorted(domains),actual)
        await page.get_by_test_id('dossier-search').fill('no-such-company-verifier')
        await page.get_by_test_id('empty-dossiers').wait_for()
        self.record('no-match empty list',await page.get_by_test_id('dossier-list').count()==0)
        await page.goto(self.args.service+'/contested')
        expected=[]
        for item in summaries:
            d=await self.json(context,'/dossiers/'+item['domain'])
            for field in FIELDS:
                f=d['fields'][field]
                if f['status']!='contested':continue
                testid='contested-item-'+d['domain']+'-'+field;expected.append(testid)
                locator=page.get_by_test_id(testid);await locator.wait_for()
                self.record(testid+' selected',await locator.get_attribute('data-value')==str(f['value']))
                link=locator if await locator.evaluate('(e)=>e.tagName')=='A' else locator.locator('a').first
                self.record(testid+' evidence link',await link.get_attribute('href')=='/dossiers/'+d['domain']+'/evidence')
        if expected:
            actual=await page.get_by_test_id('contested-list').locator('[data-testid^="contested-item-"]').evaluate_all('(els)=>els.map(e=>e.dataset.testid)')
            self.record('all contested domain/field order',actual==expected,actual,)
        else:self.record('empty contested',await page.get_by_test_id('empty-contested').count()==1)

    async def poll_interval(self,page,domain,build_start):
        """Attach before a controlled slow build; caller supplies its UI write action."""
        reads=[]
        def observed(req):
            if req.method=='GET' and req.url.endswith('/dossiers/'+domain) and 'text/html' not in req.headers.get('accept',''):
                reads.append(asyncio.get_running_loop().time())
        page.on('request',observed)
        await build_start()
        await page.get_by_test_id('dossier-state').wait_for()
        end=asyncio.get_running_loop().time()+30
        while await page.get_by_test_id('dossier-state').inner_text()=='building':
            if asyncio.get_running_loop().time()>end:raise AssertionError('UI build poll exceeds30s watchdog')
            await page.wait_for_timeout(50)
        page.remove_listener('request',observed)
        gaps=[b-a for a,b in zip(reads,reads[1:])]
        self.record('building poll<=2s',bool(gaps) and all(g<=2 for g in gaps),gaps)
    async def run(self):
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=True);context=await browser.new_context(viewport={'width':1280,'height':900})
            page=await context.new_page();page.set_default_timeout(10000)
            await self.sign_in(page);dossier=await self.dossier(page,context,self.args.domain)
            await self.evidence(page,dossier);await self.list_and_contested(page,context);await self.screenshots(page,self.args.domain)
            await browser.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ('service','domain','out','sha'):parser.add_argument('--'+key,required=True)
    args=parser.parse_args()
    if len(args.sha)!=40:parser.error('Full integrated candidate SHA required')
    review=UIReview(args);asyncio.run(review.run())
    raise SystemExit(int(any(not row['ok'] for row in review.rows)))
