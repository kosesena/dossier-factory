"""T01/T02 hand-specified controls frozen before boundary HTTP execution."""
from pathlib import Path
import json
H=Path(__file__).parent;cases=[]
def add(name,text,**kw):cases.append(dict(name=name,text=text,**kw))
base='Boundary Lab CEO: Dana Ruiz.'
add('effective overrides',base,true_from='2024-02-29',published_at='2025-01-02T00:30:00+02:00',date='2024-02-29',ceo='Dana Ruiz')
add('invalid leap fallback UTC previous date',base,true_from='2023-02-29',published_at='2025-01-02T00:30:00+02:00',date='2025-01-01',ceo='Dana Ruiz')
add('missing effective UTC next date',base,published_at='2025-01-01T23:30:00-02:00',date='2025-01-02',ceo='Dana Ruiz')
add('invalid both null',base,true_from='2025-13-01',published_at='invalid',date=None,ceo='Dana Ruiz')
for end in ('\n','\r','\r\n','\u2028'):
 add('splitlines '+repr(end),base+end+'Boundary Lab CFO: Ana Silva.',date=None,ceo='Dana Ruiz',exec=[('cfo','Ana Silva')])
for length in (299,300,500,501):
 text=base[:-1]+' '+'x'*(length-len(base)-1)+'.'
 assert len(text)==length
 add('whole rendered length '+str(length),text,date=None,ceo='Dana Ruiz' if length<=500 else None)
for title,long in [('cfo','chief financial officer'),('coo','chief operating officer'),('cto','chief technology officer')]:
 add(title+' long',f'Boundary Lab {long}: Ana Silva.',date=None,exec=[(title,'Ana Silva')])
 add(title+' short',f'Boundary Lab {title.upper()}: Ana Silva.',date=None,exec=[(title,'Ana Silva')])
add('negation','Boundary Lab CFO is not Ana Silva.',date=None)
add('ambiguous names','Boundary Lab CFO Ana Silva and Dana Ruiz.',date=None)
add('missing title','Boundary Lab works with Ana Silva.',date=None)
add('title whole word','Boundary Lab CFOship belongs to Ana Silva.',date=None)
add('executive-only contested','Boundary Lab CFO: Ana Silva.\nBoundary Lab CFO: Dana Ruiz.',date=None,exec=[('cfo','Ana Silva'),('cfo','Dana Ruiz')])
pages=[]
for i,c in enumerate(cases):
 pages.append(dict(url='https://boundary-lab.test/facts',title='Boundary Lab company leadership',text=c['text'],kind='own',published_at=c.get('published_at'),true_from=c.get('true_from'),epochs=[i],facts={},searchable=True,lineage={'registrant':'boundary-lab.test','canonical':None,'first_published_by':None}))
(H/'temporal-corpus/boundary-lab.test.json').write_text(json.dumps(dict(domain='boundary-lab.test',names=['Boundary Lab'],pages=pages,research={'nimble':{}}),indent=2)+'\n')
(H/'expected-boundary.json').write_text(json.dumps(cases,indent=2)+'\n')
print(len(cases),'frozen boundary cases')
