"""Rescore pinned variant outputs against the frozen independent browser-text oracle."""
import json
from pathlib import Path
H=Path(__file__).parent
expected=json.loads((H/'expected-epoch0.json').read_text())['companies']
outputs=json.loads((H/'efficiency/s2_outputs.json').read_text())
result={}
def key(c):return json.dumps(c['value'],sort_keys=True),c['url']
for variant,companies in outputs.items():
 rows=[]
 for domain,row in companies.items():
  wanted={(f,*key(c)) for f,x in expected[domain].items() for c in x['candidates']}
  have={(f,*key(c)) for f,x in row['fields'].items() for c in x['candidates']}
  correctfields=sum(x['value'] is not None and row['fields'][f]['value']==x['value'] for f,x in expected[domain].items())
  rows.append(dict(domain=domain,units=row['units'],correct_candidates=len(wanted&have),missing=len(wanted-have),unsupported=len(have-wanted),correct_fields=correctfields))
 result[variant]={'rows':rows,**{k:sum(r[k] for r in rows) for k in ('units','correct_candidates','missing','unsupported','correct_fields')}}
(H/'efficiency-independent.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
