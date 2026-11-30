"""Hand-computed Stage4 preparation checks; never exercises a candidate."""
from copy import deepcopy
import json
from pathlib import Path
from lineage_oracle import *

ROWS = []
def check(label, actual, expected):
    ROWS.append({'check': label, 'actual': actual, 'expected': expected, 'pass': actual == expected})

D = 'acme-robotics.test'
U = f'https://{D}/a'
def page(**h):
    return ''.join(f'{k.replace("_", "-")}: {v}\n' for k, v in h.items()) + '\nAcme Robotics CEO: Dana Ruiz.'
def c(value='Bluebird Capital', origin='a.test', kind='news', start='2025-01-01', field='investors', title=None, url=None):
    row = dict(field=field, value=value, origin=origin, kind=kind, true_from=start,
               url=url or f'https://{origin}/facts', provider='nimble', published_at=None, excerpt='Supported sentence.')
    if title:
        row['title'] = title
    return row

def run():
    for raw, expected in [(' WWW.Acme-Robotics.TEST. ', D), ('a.test', 'a.test'), ('localhost', None),
                          ('https://a.test', None), ('a..test', None), ('-a.test', None), ('a-.test', None),
                          ('a'*64+'.test', None), (None, None)]:
        check('domain '+str(raw), domain(raw), expected)
    for label, url, h, expected in [
        ('own default', U, {}, ('own', D, False)),
        ('invalid registrant fallback', U, {'Registrant': 'not/url'}, ('own', D, False)),
        ('fake own', 'https://fake.test/a', {'Kind':'own'}, ('aggregator','fake.test',False)),
        ('lookalike', 'https://fake.test/a', {'Kind':'own','Registrant':'bad.test'}, ('aggregator','bad.test',True)),
        ('hosted company own', 'https://host.test/a', {'Kind':'own','Registrant':D}, ('own',D,True)),
        ('own companyhost badregistrant', U, {'Registrant':'bad.test'}, ('aggregator','bad.test',False)),
        ('non-own filing', 'https://r.test/a', {'Kind':'filing','Registrant':'r.test'}, ('filing','r.test',False)),
    ]:
        info = page_info(D,url,page(**h))
        check(label, (info['kind'],info['registrant'],info['lookalike']), expected)
    urls = [f'https://h{i}.test/a' for i in range(5)]
    pages = {u: page(Canonical=urls[i+1]) if i<4 else page(Registrant='final.test') for i,u in enumerate(urls)}
    check('fourth hop fallback', origin(D,urls[0],pages), ('h4.test',urls[1:4]))
    check('three hops reaches registrant', origin(D,urls[1],pages), ('final.test',urls[2:]))
    check('budget stops original', origin(D,urls[0],pages,lambda _:False), ('h1.test',[]))
    check('unserved original', origin(D,urls[0],{urls[0]:pages[urls[0]]}), ('h1.test',[urls[1]]))
    check('self canonical', origin(D,U,{U:page(Canonical=U,Registrant='reg.test')}), ('reg.test',[]))
    check('first publisher wins', origin(D,U,{U:page(First_Published_By=' WWW.Wire.TEST. ',Canonical=urls[0])}), ('wire.test',[]))
    check('lookalike collapses company origin',origin(D,urls[0],{urls[0]:page(Kind='own',Registrant='other.test')}), (D,[]))
    loop={urls[0]:page(Canonical=urls[1]),urls[1]:page(Canonical=urls[0])}
    check('cycle finite fourth host', origin(D,urls[0],loop), ('h0.test',[urls[1],urls[0],urls[1]]))
    check('invalid first publisher ignored', origin(D,U,{U:page(First_Published_By='bad',Registrant='r.test')}), ('r.test',[]))
    cases = [
        ('Acme Robotics investors include Bluebird Capital and Northwind Ventures.', ['Bluebird Capital','Northwind Ventures']),
        ('Acme Robotics raised $40M in a round led by General Atlantic.', ['General Atlantic']),
        ('Acme Robotics is led by Dana Ruiz.', []),
        ('Acme Robotics raised 40 million dollars backed by Atlas.', ['Atlas']),
        ('Acme Robotics raised €40M backed by Atlas.', []),
        ('Acme Robotics reportedly has investors Bluebird Capital.', []),
        ('Other Company investors include Bluebird Capital.', []),
        ('Acme Robotics investors include BLUEBIRD Capital.', []),
        ('Acme Robotics investors include Müller Equity.', ['Müller Equity']),
        ('Acme Robotics investors include New Bluebird Capital.', ['New Bluebird Capital']),
        ('Acme Robotics investors include Bluebird Capital Advisors.', []),
        ('Acme Robotics investors include Capital.', []),
        ('Acme Robotics investors include Bluebird  Capital.', ['Bluebird Capital']),
        ('Acme Robotics raised $40M led by General Atlantic and backed by Atlas.', ['General Atlantic','Atlas']),
        ('Acme Robotics participated with Northwind Fund.', ['Northwind Fund']),
        ('Acme Robotics investors include Bluebird Capital. Dana Ruiz is CEO.', []),
        ('Acme Robotics investor Bluebird Capital investors Northwind Ventures.', ['Bluebird Capital','Northwind Ventures']),
        ('Acme Robotics investorx Bluebird Capital.', []),
    ]
    cases += [(f'Acme Robotics investor Bluebird {s}.',[f'Bluebird {s}']) for s in sorted(SUFFIXES)]
    for text, expected in cases:
        check('investor support '+text, investor_support(D,text), expected)
    for kind, expected in [('own',['Bluebird Capital']),('filing',['Bluebird Capital']),('news',None),('aggregator',None),(None,None)]:
        check('membership authority '+str(kind),choose([c(kind=kind)],'investors')['value'],expected)
    check('syndication no membership',choose([c(url='https://x.test/a'),c(url='https://y.test/b')],'investors')['value'],None)
    pair=[c(),c(origin='b.test',start='2024-01-01')]
    selected=choose(pair,'investors')
    check('two origins membership',selected['value'],['Bluebird Capital'])
    check('investor earliest date',selected['true_from'],'2024-01-01')
    check('all supporting selected',[x['selected'] for x in selected['candidates']],[True,True])
    check('origins sorted',selected['origins'],['a.test','b.test'])
    check('corroborated pair',selected['corroborated'],True)
    mixed=choose(pair+[c('Atlas Ventures',kind='filing',start=None)],'investors')
    check('members sorted',mixed['value'],['Atlas Ventures','Bluebird Capital'])
    check('member null field date',mixed['true_from'],None)
    check('union not per-member corroboration',mixed['corroborated'],False)
    check('unknown candidates preserved',len(choose([c()],'investors')['candidates']),1)
    check('unknown origins empty',choose([c()],'investors')['origins'],[])
    check('unknown unselected',choose([c()],'investors')['candidates'][0]['selected'],False)
    same=choose(pair+[c('Nonmember Equity')],'investors')
    check('nonmember excluded value',same['value'],['Bluebird Capital'])
    check('nonmember excluded citations',len(same['citations']),2)
    old=choose([c(kind='own',start='2025-03-01')],'investors')
    for label, after, expected in [
        ('retroactive addition',choose([c(kind='own',start='2025-03-01'),c('Atlas Ventures',kind='filing',start='2025-02-01')],'investors'),'correction'),
        ('equal addition',choose([c(kind='own',start='2025-03-01'),c('Atlas Ventures',kind='filing',start='2025-03-01')],'investors'),'correction'),
        ('later addition',choose([c(kind='own',start='2025-03-01'),c('Atlas Ventures',kind='filing',start='2025-04-01')],'investors'),'change'),
        ('removal',choose([],'investors'),'change'),
        ('unchanged metadata',choose([c(kind='filing',start=None)],'investors'),None),
    ]:
        check(label,classify('investors',old,after),expected)
    standing=Standing()
    first=standing.add('ceo',choose([c('Dana Ruiz',field='ceo')],'ceo'),'t1')
    second=standing.add('ceo',choose([c('Dana Ruiz',field='ceo',origin='b.test')],'ceo'),'t2')
    check('single first standing',first['corroborated_since'],None)
    check('accumulate across builds',second['corroborated_since'],'t2')
    check('current false standing true',second['corroborated'],False)
    check('unchanged keeps since',standing.add('ceo',choose([c('Dana Ruiz',field='ceo')],'ceo'),'t3')['corroborated_since'],'t2')
    standing.add('ceo',choose([],'ceo'),'t4')
    check('reappearance resets',standing.add('ceo',choose([c('Dana Ruiz',field='ceo')],'ceo'),'t5')['corroborated_since'],None)
    for limit in (1,2,3,24,25,26,79,80,81):
        ledger=BudgetLedger(limit)
        accepted=0
        for i in range(100):
            accepted += ledger.reserve(str(i),'one',1)
        check(f'ledger boundary {limit}',(accepted,ledger.spent),(min(limit,80),min(limit,80)))
    ledger=BudgetLedger(25)
    check('reserve research exact',ledger.reserve('r','a',25),True)
    check('second build blocked',ledger.reserve('s','b',1),False)
    ledger.answer('r',refused=True)
    check('refund releases batch',ledger.spent,0)
    check('D4-7 refund does not reopen closed batch',ledger.reserve('closed-retry','a',25),False)
    ledger=BudgetLedger(25)
    ledger.reserve('r','a',25)
    ledger.answer('r',refused=True)
    check('retry rereserves',ledger.reserve('r2','a',25),True)
    ledger.crash()
    check('crash retains reserve',ledger.spent,25)
    ledger=BudgetLedger(80)
    for i in range(50):
        ledger.reserve(str(i),str(i),3)
    check('shared50 total',ledger.spent,78)
    check('shared50 smaller call still refused after closure',ledger.reserve('tail','other',2),False)
    check('shared50 retains remainder unused',ledger.spent,78)
    check('shared50 over rejected',ledger.reserve('over','other',1),False)
    check('closed batch free call also refused',ledger.reserve('poll','other',0),False)
    ledger=BudgetLedger(200)
    ledger.reserve('full','one',80)
    check('perbuild cap rejects',ledger.reserve('over-one','one',1),False)
    check('perbuild cap does not close unrelated batch work',ledger.reserve('second','two',1),True)
    # Temporal positive controls, including standing versus current corroboration.
    model=Timeline(D)
    def version(rows):
        pages={}
        for item in rows:
            p=pages.setdefault(item['url'],{'url':item['url'],'true_from':item['true_from'],'candidates':[]})
            p['candidates'].append(item)
        return list(pages.values())
    t1,t2,t3,t4=[f'2026-03-0{i}T09:00:00Z' for i in range(1,5)]
    model.add(t1,version([c('Dana Ruiz',field='ceo'),c(kind='own')]),3)
    model.add(t2,version([c('Dana Ruiz',origin='b.test',field='ceo'),c(origin='b.test',kind='filing')]),3)
    check('timeline selected learned remains',model.current['ceo']['learned_at'],t1)
    check('timeline current single standing two',model.current['ceo']['corroborated_since'],t2)
    check('timeline no unchanged feed',len(model.feed),0)
    check('timeline investor standing accumulates',model.current['investors']['corroborated_since'],t2)
    model.add(t3,[],25,'failed')
    check('failed no standing mutation',model.current['ceo']['corroborated_since'],t2)
    check('failed spending in snapshot',model.snapshot(t3)['spent_units'],31)
    check('historical before standing',model.snapshot(t1)['fields']['ceo']['corroborated_since'],None)
    check('page omission preserves earlier active value',model.values('2025-02-01',t3)['ceo']['value'],'Dana Ruiz')
    model.add(t4,[],0)
    check('ready disappearance history time',model.history['ceo'][-1]['learned_at'],t4)
    check('ready disappearance unknown since',model.current['ceo']['corroborated_since'],None)
    check('investors feed last',model.feed[-1]['field'],'investors')
    ana=[c('Ana Silva',field='executives',title='cfo',origin=o) for o in ('a.test','b.test')]
    ben=[c('Ben Okafor',field='executives',title='cto',origin='c.test')]
    state=Standing()
    check('D4-6 original member qualifies',state.add('executives',choose(ana,'executives'),t1)['corroborated_since'],t1)
    check('D4-6 weaker join blocks',state.add('executives',choose(ana+ben,'executives'),t2)['corroborated_since'],None)
    check('D4-6 weaker removal recovers old threshold',state.add('executives',choose(ana,'executives'),t3)['corroborated_since'],t1)
    ben2=ben+[c('Ben Okafor',field='executives',title='cto',origin='d.test')]
    check('D4-6 qualified join uses join time',state.add('executives',choose(ana+ben2,'executives'),t4)['corroborated_since'],t4)
    state.add('executives',choose(ana,'executives'),'t5')
    check('D4-6 rejoin clears earlier standing sources',state.add('executives',choose(ana+ben,'executives'),'t6')['corroborated_since'],None)
    check('D4-6 rejoin reaches new threshold',state.add('executives',choose(ana+ben2,'executives'),'t7')['corroborated_since'],'t7')
    state=Standing()
    qualified=[c('Bluebird Capital',origin=o) for o in ('a.test','b.test')]
    other=[c('Atlas Ventures',kind='own',origin='c.test')]
    state.add('investors',choose(qualified,'investors'),t1)
    check('D4-6 investor uncorroborated own member blocks',state.add('investors',choose(qualified+other,'investors'),t2)['corroborated_since'],None)
    check('D4-6 investor member removal restores threshold',state.add('investors',choose(qualified,'investors'),t3)['corroborated_since'],t1)
    from prepare import expected
    original='https://wire.test/original'
    company={'domain':D,'pages':[
        {'url':U,'text':'Acme Robotics CEO: Dana Ruiz.','kind':'own','epochs':[0],
         'lineage':{'registrant':D,'canonical':original}},
        {'url':original,'text':'Acme Robotics raised $40M.','kind':'filing','epochs':[0],
         'searchable':False,'lineage':{'registrant':'wire.test'}}]}
    lineage_only=expected(company,0)
    check('D4-8 lineage original still resolves origin',lineage_only['fields']['ceo']['origins'],['wire.test'])
    check('D4-8 lineage original has no candidates',lineage_only['fields']['funding_total']['value'],None)
    check('D4-8 lineage original has no page version',len(lineage_only['pages']),1)
    company['pages'][1]['searchable']=True
    evidence_original=expected(company,0)
    check('D4-8 evidence original positive candidates',evidence_original['fields']['funding_total']['value'],40000000)
    check('D4-8 evidence original positive version',len(evidence_original['pages']),2)
    for url, wanted in [('https://bogus/x','bogus'),('https://localhost/x','localhost'),
                        ('https://under_score.test/x','under_score.test'),('https://127.0.0.1/x','127.0.0.1'),
                        ('https://[2001:db8::1]/x','2001:db8::1'),('https://a\\b.test/x','a\\b.test'),
                        ('https://WWW.X.TEST.../x','x.test'),('https://[/p',None),('https:///p',None)]:
        check('D4-10/11 URL host '+url,host(url),wanted)
    original='https://a\\b.test/x'
    copies={u:page(Kind='news', Canonical=original) for u in ('https://news.test/copy','https://wire.test/copy')}
    origins=[origin(D,u,copies)[0] for u in copies]
    check('D4-11 backslash copies exact origin',origins,['a\\b.test','a\\b.test'])
    check('D4-11 copies are one source',len(set(origins)),1)
    check('D4-12 imported trailing-dot host matches new build',host('https://X.test./old'),host('https://x.test/new'))
    output={'kind':'preparation self-checks, not candidate tests','checks':ROWS,'passed':sum(r['pass'] for r in ROWS),'total':len(ROWS)}
    Path(__file__).with_name('oracle-results.json').write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in output.items() if k!='checks'}))
    for row in ROWS:
        if not row['pass']:
            print(json.dumps(row,ensure_ascii=False))
    assert all(r['pass'] for r in ROWS)

if __name__=='__main__':
    run()
