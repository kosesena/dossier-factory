"""D4-13 finite independent bidirectional properties; no network, seed41313."""
import json,random,sys,tempfile
from pathlib import Path
from copy import deepcopy
from urllib.parse import urlsplit
from lineage_oracle import host,domain,emittable
sys.path.insert(0,sys.argv[1])
from app.research.lineage import url_host,_domain,is_emittable
from app.origins import is_origin
from app.history import record_ready
from app.state import State,Dossier
from app.snapshot import export_document,import_document
from app.storage import Store
from app.clock import Clock
from app.errors import ApiError
rows=[];counts={};failures={}
def check(name,ok,actual=None):
 counts[name]=counts.get(name,0)+1
 if not ok:failures.setdefault(name,[]).append(actual)
def document(origin,url='https://news.test/a'):
 s=State();d=Dossier('d-fixture','fixture.test');s.dossiers[d.domain]=d
 c=dict(field='ceo',value='Dana Ruiz',url=url,origin=origin,provider='nimble',excerpt='Fixture CEO: Dana Ruiz.',kind='news',published_at=None,true_from=None)
 record_ready(s,d,'2026-03-01T09:00:00Z',1,[dict(url=url,true_from=None,candidates=[c])])
 return export_document(s)
def imports(origin,url='https://news.test/a'):
 doc=document(origin,url)
 try:
  result=export_document(import_document(doc));return 204,result==doc
 except ApiError as e:return e.status,e.code=='validation_failed'
def fallback(url):
 # Legacy fallback is specified separately from ordinary origin spelling.
 try:return (urlsplit(url).hostname or '').removesuffix('.').removeprefix('www.') or url
 except ValueError:return url
rng=random.Random(41313)
alphabet='abcXYZ019.-_%:/@[]\\ ?#\t\nüé'
named=['2001:DB8::1','2001:db8::1','2001:0db8::1','fe80::1%en0','o%2ETest','o%2etest','www.www.example.test','a\\b.test','bücher.test','.', '..','[v1.a:b]']
strings=named+[''.join(rng.choice(alphabet) for _ in range(rng.randrange(0,42))) for i in range(4096-len(named))]
emitted=set()
for text in strings:
 url='https://'+text+'/p'
 actual=url_host(url);expected=host(url) or ''
 check('URL host agrees with independent model',actual==expected,dict(input=text,actual=actual,expected=expected))
 header=_domain(text);wanted=domain(text)
 check('header domain agrees with independent model',header==wanted,dict(input=text,actual=header,expected=wanted))
 for origin in (actual,header):
  if origin:emitted.add(origin)
 accepted=is_origin(text,'https://news.test/a');wanted=emittable(text)
 check('ordinary import predicate iff independent emittable',accepted==wanted,dict(input=text,actual=accepted,expected=wanted))
 status,exact=imports(text)
 check('whole document agrees and rejects with422',status==(204 if wanted else 422) and exact,dict(input=text,status=status,expected=wanted))
for origin in sorted(emitted):
 check('every emitted origin independently emittable',emittable(origin),origin)
 status,exact=imports(origin)
 check('every emitted origin whole-document roundtrip',status==204 and exact,dict(origin=origin,status=status))
for url in ['https://[fe80::1%25en0]/old','https://../old','https://[/old','https:///old']:
 own=fallback(url);other=fallback('https://[fe80::2%25other]/old')
 for value,wanted in [(own,True),(other,False),('example.test',True)]:
  status,exact=imports(value,url)
  check('own-URL fallback exception exact',status==(204 if wanted else 422) and exact,dict(url=url,value=value,status=status,expected=wanted))
# A small fixed emitted subset exercises actual disk reload, not merely parsing.
for origin in ['2001:db8::1','2001:0db8::1','a\\b.test','o%2etest','bücher.test','www.example.test']:
 doc=document(origin)
 with tempfile.TemporaryDirectory() as t:
  a=Store(Path(t),Clock());a.replace(import_document(doc));a._db.close()
  b=Store(Path(t),Clock());check('emitted disk reload exact',export_document(b.state)==doc,origin);b._db.close()
for name,n in counts.items():rows.append(dict(check=name,ok=name not in failures,cases=n,failures=failures.get(name,[])[:20]))
result=dict(candidate_sha='6f3b582e0c670b840b55a1cff2bb2183f99bf5de',seed=41313,generated_strings=len(strings),distinct_emitted=len(emitted),checks=rows,kind='bounded sampled property; independent model plus actual import and selected SQLite reloads; not proof')
Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(checks=len(rows),cases=sum(counts.values()),failed=[r for r in rows if not r['ok']]),ensure_ascii=True))
