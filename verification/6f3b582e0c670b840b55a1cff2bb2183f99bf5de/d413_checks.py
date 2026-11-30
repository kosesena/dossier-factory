"""Hand-declared D4-13 preparation checks; no product import or candidate run."""
from pathlib import Path
import json
from lineage_oracle import host,emittable
H=Path(__file__).parent;rows=[]
for case in json.loads((H/'origin-shape-expectations.json').read_text())['cases']:
 actual=emittable(case['origin']);wanted=case['expected_status']==204
 rows.append(dict(check='ordinary origin '+repr(case['origin']),actual=actual,expected=wanted,ok=actual==wanted))
for url,wanted in [('https://[2001:DB8::1]/x','2001:db8::1'),('https://[2001:0db8::1]/x','2001:0db8::1'),('https://[fe80::1%25en0]/x',None),('https://[fe80::1%en0]/x',None),('https://o%2ETest/x','o%2etest'),('https://WWW.www.Example.test.../x','www.example.test'),('https://bad host/x',None),('https://[v1.a:b]/x',None),('https://../x',None)]:
 actual=host(url);rows.append(dict(check='URL '+url,actual=actual,expected=wanted,ok=actual==wanted))
 if actual:rows.append(dict(check='emitted roundtrip '+url,ok=emittable(actual)))
(H/'d413-preparation-results.json').write_text(json.dumps({'kind':'independent hand-declared preparation self-checks, not candidate tests','checks':rows,'passed':sum(r['ok'] for r in rows),'total':len(rows)},indent=2,ensure_ascii=False)+'\n')
assert all(r['ok'] for r in rows),[r for r in rows if not r['ok']]
print(json.dumps({'checks':len(rows),'failed':0}))
