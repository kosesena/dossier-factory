"""S01/02/06/07/08 bounded pure-module comparison against pre-frozen oracle."""
import argparse,asyncio,itertools,json,sys
from pathlib import Path
from copy import deepcopy
import lineage_oracle as oracle
from temporal_review import canonical
p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('--out',default='pure-rules.json');p.add_argument('--fault-only',action='store_true');a=p.parse_args()
sys.path.insert(0,a.stage)
from app.research import lineage,selection,support,changes
rows=[];D='acme-robotics.test';U='https://acme-robotics.test/a'
def check(label,actual,expected):rows.append(dict(check=label,ok=canonical(actual)==canonical(expected),actual=actual,expected=expected))
def page(**h):return ''.join(k.replace('_','-')+': '+v+'\n' for k,v in h.items())+'\nAcme Robotics CEO: Dana Ruiz.'
def c(value='Bluebird Capital',origin='a.test',kind='news',start='2025-01-01',field='investors',title=None):
    row=dict(field=field,value=value,origin=origin,kind=kind,true_from=start,url='https://'+origin+'/facts',provider='nimble',published_at=None,excerpt='Supported sentence.')
    if title:row['title']=title
    return row
def chosen(found,field):
    clean=[{k:v for k,v in x.items() if k!='field'} for x in found]
    return {'investors':selection.select_investors,'executives':selection.select_executives}.get(field,selection.select)(clean)
async def origin_case(label,url,pages,allow=True):
    calls=[]
    async def obtain(u):
        if not allow:return None
        calls.append(u);return pages.get(u)
    actual=await lineage.origin_of(url,pages[url],D,obtain)
    expected,fetches=oracle.origin(D,url,pages,(lambda _:False) if not allow else None)
    check(label+' origin',actual,expected);check(label+' <=3 fetch trace',calls,fetches)
async def run():
    await origin_case('First-Published-By priority',U,{U:page(First_Published_By=' WWW.Wire.TEST. ',Canonical='https://x.test/a',Registrant='other.test')})
    if a.fault_only:return
    for url in (U,'https://host.test/a'):
      for reg in (D,'other.test',' WWW.ACME-ROBOTICS.TEST. ','not/url','localhost',''):
       for kind in ('own','filing','news','aggregator','invalid',''):
        text=page(Registrant=reg,Kind=kind);expected=oracle.page_info(D,url,text)
        check('registrant/kind '+url+reg+kind,[lineage.registrant_of(text,url),lineage.kind_of(text,url,D),lineage.is_lookalike(text,url)],[expected['registrant'],expected['kind'],expected['lookalike']])
    urls=[f'https://h{i}.test/a' for i in range(5)]
    for n in range(1,5):
        pages={u:page(Canonical=urls[i+1]) if i<n else page(Registrant='last.test') for i,u in enumerate(urls[:n+1])}
        await origin_case('chain'+str(n),urls[0],pages)
    await origin_case('unserved',urls[0],{urls[0]:page(Canonical=urls[1])})
    await origin_case('unaffordable',urls[0],{urls[0]:page(Canonical=urls[1]),urls[1]:page(Registrant='last.test')},False)
    await origin_case('loop',urls[0],{urls[0]:page(Canonical=urls[1]),urls[1]:page(Canonical=urls[0])})
    await origin_case('self',U,{U:page(Canonical=U,Registrant='r.test')})
    for phrase,suffix in itertools.product(oracle.PHRASES,sorted(oracle.SUFFIXES)):
        text=f'Acme Robotics {phrase} Bluebird {suffix}.'
        check('support '+text,support.supported_values(text,D,'investors'),oracle.investor_support(D,text))
    for text in ['Acme Robotics raised $40M in a round led by General Atlantic.','Acme Robotics raised 40 million dollars backed by Atlas.','Acme Robotics raised €40M backed by Atlas.','Acme Robotics is led by Dana Ruiz.','Other Company investors include Bluebird Capital.','Acme Robotics reportedly has investors Bluebird Capital.','Acme Robotics investors include BLUEBIRD Capital.','Acme Robotics investors include Müller Equity.','Acme Robotics investors include Bluebird Capital Advisors.','Acme Robotics investors include Capital.','Acme Robotics investors include Bluebird  Capital.','Acme Robotics investor Bluebird Capital investors Northwind Ventures.','Acme Robotics investorx Bluebird Capital.','Acme Robotics investors include Bluebird Capital. Dana Ruiz is CEO.']:
        check('support '+text,support.supported_values(text,D,'investors'),oracle.investor_support(D,text))
    cases=[[c(kind=k)] for k in ('own','filing','news','aggregator',None)]
    pair=[c(),c(origin='b.test',start='2024-01-01')]
    cases += [pair,pair+[c('Atlas Ventures',kind='filing',start=None)],pair+[c('Nonmember Equity')],[c(),dict(c(),url='https://copy.test/a')],[]]
    for i,found in enumerate(cases):
        actual=chosen(found,'investors');expected=oracle.choose(found,'investors');expected.pop('corroborated_since',None)
        check('member selection '+str(i),actual,expected)
    before=chosen([c(kind='own',start='2025-03-01')],'investors')
    for date in ('2025-02-01','2025-03-01','2025-04-01',None):
        found=[c(kind='own',start='2025-03-01'),c('Atlas Ventures',kind='filing',start=date)]
        after=chosen(found,'investors')
        check('change/correction '+str(date),changes.entry_type('investors',before,after,first_ready=False),oracle.classify('investors',before,after))
asyncio.run(run())
Path(a.out).write_text(json.dumps({'candidate_sha':'c5f409a582b17aa3c9957c5e00a7b0e40a66a16a','fault':a.fault_only,'checks':rows},indent=2)+'\n')
print(json.dumps({'checks':len(rows),'failed':[x for x in rows if not x['ok']]}))
