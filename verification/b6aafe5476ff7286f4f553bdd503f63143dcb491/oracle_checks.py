"""Hand-computed boundary checks for reviewer oracle, not product tests."""
from copy import deepcopy
import json
from pathlib import Path
from temporal_oracle import Timeline, page_version, effective, choose, classify, executive_support

rows=[]
def check(name, actual, expected):
    rows.append({'check': name, 'ok': actual == expected, 'actual': actual, 'expected': expected})

D='temporal.test'; URL='https://temporal.test/a'
def page(name, start, url=URL, title='CEO'):
    prefix=f'Kind: own\n'+(f'Effective: {start}\n' if start is not None else '')+'\n'
    return page_version(D,url,prefix+f'temporal.test {title}: {name}.')

for raw, pub, expected in [('2024-02-29','2026-01-01T00:00:00Z','2024-02-29'),
                            ('2025-02-29','2026-01-01T00:30:00+01:00','2025-12-31'),
                            (None,'2026-01-01T23:30:00-02:00','2026-01-02'),
                            ('2025-2-01',None,None),(None,None,None)]:
    check('effective '+str(raw)+str(pub),effective('Kind: own\n'+(f'Effective: {raw}\n' if raw else '')+'\nText',pub),expected)
for title,longform in [('cfo','chief financial officer'),('coo','chief operating officer'),('cto','chief technology officer')]:
    for phrase in (title.upper(),longform):
        check('executive '+phrase,executive_support(D,title,f'temporal.test {phrase}: Ana Silva.'),'Ana Silva')
    check('executive negated '+title,executive_support(D,title,f'temporal.test {title.upper()}: not Ana Silva.'),None)
    check('executive ambiguous '+title,executive_support(D,title,f'temporal.test {title.upper()}: Ana Silva or Mia Chen.'),None)

m=Timeline(D)
t0='2026-03-01T09:00:00Z';t1='2026-03-02T09:00:00Z';t2='2026-03-02T12:00:00+03:00';t3='2026-03-03T09:00:00Z'
m.add(t0,[page('Dana Ruiz','2025-01-01')],10)
check('first history initial',m.history['ceo'][0]['type'],'initial')
check('first no feed',len(m.feed),0)
check('asof beforefirst',m.snapshot('2026-03-01T08:59:59Z'),None)
check('values before effective',m.values('2024-12-31',t0)['ceo']['value'],None)
check('values at effective',m.values('2025-01-01',t0)['ceo']['value'],'Dana Ruiz')
m.add(t1,[page('Lee Park','2025-03-01')],11)
check('forward change',m.feed[-1]['type'],'change')
m.add(t2,[page('Sam Ortiz','2025-02-01')],12)
check('backdated correction',m.feed[-1]['type'],'correction')
check('equivalent instant last build',m.snapshot(t1)['fields']['ceo']['value'],'Sam Ortiz')
check('backdated removed future version',m.values('2025-04-01',t2)['ceo']['value'],'Sam Ortiz')
check('earlier version retained',m.values('2025-01-31',t2)['ceo']['value'],'Dana Ruiz')
check('historical no future correction',m.values('2025-04-01',t0)['ceo']['value'],'Dana Ruiz')
check('same timestamp total spending',m.snapshot(t1)['spent_units'],33)
m.add(t3,[],5,'failed')
check('failed spend included',m.snapshot(t3)['spent_units'],38)
check('failed fields unchanged',m.snapshot(t3)['fields']['ceo']['value'],'Sam Ortiz')
check('failed no feed',len(m.feed),2)
empty={'url':URL,'true_from':'2025-04-01','candidates':[]}
m.add('2026-03-04T09:00:00Z',[empty],2)
check('empty ends version',m.values('2025-04-01','2026-03-04T09:00:00Z')['ceo']['value'],None)
check('empty prior date unaffected',m.values('2025-03-31','2026-03-04T09:00:00Z')['ceo']['value'],'Sam Ortiz')
check('unknown times null',m.current['ceo']['learned_at'],None)
check('D3-6 null history build time',m.history['ceo'][-1]['learned_at'],'2026-03-04T09:00:00Z')
check('null feed build time',m.feed[-1]['learned_at'],'2026-03-04T09:00:00Z')
check('removal change',m.feed[-1]['type'],'change')
m.add('2026-03-05T09:00:00Z',[page('Dana Ruiz',None)],1)
check('null replaces all history versions',m.values('2025-01-01','2026-03-05T09:00:00Z')['ceo']['value'],None)
check('candidate first seen survives return',m.current['ceo']['candidates'][0]['learned_at'],t0)
check('selected return learned now',m.current['ceo']['learned_at'],'2026-03-05T09:00:00Z')
before=len(m.feed)
m.add('2026-03-06T09:00:00Z',[page('Dana Ruiz','2024-01-01')],1)
check('same value metadata no feed',len(m.feed),before)
check('same selected learned preserved',m.current['ceo']['learned_at'],'2026-03-05T09:00:00Z')
check('candidate retrieved updated',m.current['ceo']['candidates'][0]['retrieved_at'],'2026-03-06T09:00:00Z')
m.add('2026-03-07T09:00:00Z',[page('Mia Chen','2025-01-01',URL+'/other','COO')],1)
check('omitted URL retained in values',m.values('2025-01-01','2026-03-07T09:00:00Z')['ceo']['value'],'Dana Ruiz')
check('omitted URL absent current',m.current['ceo']['value'],None)
old=choose(page('Ana Silva','2025-02-01',title='CFO')['candidates'],'executives')
new=choose(page('Mia Chen','2025-01-01',title='CFO')['candidates'],'executives')
check('executive correction',classify('executives',old,new),'correction')
add=choose(page('Mia Chen','2025-01-01',title='CFO')['candidates']+page('Lee Park','2024-01-01',title='COO')['candidates'],'executives')
check('executive added title change',classify('executives',old,add),'change')
check('executive member order',[v['title'] for v in add['value']],['cfo','coo'])
check('executive latest date',add['true_from'],'2025-01-01')
withnull=choose(page('Mia Chen','2025-01-01',title='CFO')['candidates']+page('Lee Park',None,title='COO')['candidates'],'executives')
check('executive any null ->null',withnull['true_from'],None)
check('executive exactly one selected per title',sum(c['selected'] for c in withnull['candidates']),2)
equal=choose(page('Mia Chen','2025-02-01',title='CFO')['candidates'],'executives')
check('executive equal date correction',classify('executives',old,equal),'correction')
check('executive removal change',classify('executives',old,choose([],'executives')),'change')
n=Timeline(D)
n.add(t0,[],0)
n.add(t1,[page('Dana Ruiz','2025-01-01')],1)
check('first ready unknown later change',n.history['ceo'][0]['type'],'change')
check('first ready unknown later feed',len(n.feed),1)
revised=page('Dana Ruiz','2025-01-01')
revised['candidates'][0]['provider']='tavily'
n.add(t3,[revised],1)
check('provider change new candidate learned',n.current['ceo']['candidates'][0]['learned_at'],t3)
check('provider change same selected learned',n.current['ceo']['learned_at'],t1)
check('provider change no selected feed',len(n.feed),1)
other=page('Dana Ruiz','2025-01-01',URL+'/new')
n.add('2026-03-04T09:00:00Z',[other],1)
check('URL change new candidate learned',n.current['ceo']['candidates'][0]['learned_at'],'2026-03-04T09:00:00Z')
Path(__file__).with_name('oracle-selfchecks.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps({'checks':len(rows),'failed':[r for r in rows if not r['ok']]}))
assert all(r['ok'] for r in rows)
