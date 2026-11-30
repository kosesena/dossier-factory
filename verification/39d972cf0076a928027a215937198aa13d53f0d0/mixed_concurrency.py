"""T07 fifty simultaneous read/write requests against ready persistent service."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import time,json
from http_base import Review
from temporal_oracle import FIELDS,classify
from temporal_review import canonical
H=Path(__file__).parent
r=Review(SimpleNamespace(service='http://127.0.0.1:18941',mock='http://127.0.0.1:18932',expected=str(H/'expected-epoch0.json'),out=str(H/'mixed-concurrency.json'),sha='39d972cf0076a928027a215937198aa13d53f0d0'))
try:
 r.token=r.expect('POST','/auth/login',200,{'email':'ada@example.com','password':'correct horse'},token=False)['token']
 domain='corvid-security.test';before=r.expect('GET','/dossiers/'+domain,200);old=r.expect('GET','/changes?limit=200',200)
 r.expect('POST','/_mock/reset',204,{'epoch':0},admin=True,token=False);r.fault('delay',.9)
 r.expect('POST','/_test/clock',204,{'now':'2026-03-03T09:00:00Z'},token=False)
 paths=['/changes?limit=200','/dossiers/'+domain+'/history','/dossiers?limit=200']
 def work(i):return r.request('POST',f'/dossiers/{domain}/refresh',key='mixed-'+str(i)) if i<20 else r.request('GET',paths[i%3])
 with ThreadPoolExecutor(max_workers=50) as pool:results=list(pool.map(work,range(50)))
 after=r.terminal(domain,30);feed=r.expect('GET','/changes?limit=200',200)
 expected=old['changes'][:]
 for field in FIELDS:
  kind=classify(field,before['fields'][field],after['fields'][field])
  if kind:expected.append(dict(seq=(expected[-1]['seq'] if expected else 0)+1,domain=domain,field=field,type=kind,**{'from':before['fields'][field]['value'],'to':after['fields'][field]['value']},true_from=after['fields'][field]['true_from'],learned_at='2026-03-03T09:00:00Z'))
 r.record('G10/§2','50 mixed valid within5s',all(s==(202 if i<20 else 200) and t<5 for i,(s,b,t) in enumerate(results)))
 r.record('G10','feed once/ordered after mixed requests',canonical(feed)==canonical({'changes':expected,'has_more':False}),feed)
 r.record('G10','one build under50mixed',sum(x['method']=='search' and x['query']==domain and x['status']==200 for x in r.calls())==1)
 r.artifacts={'before':before,'after':after,'feed':feed,'max_request':max(x[2] for x in results)}
finally:r.save()
