"""Independent rescore of pinned experiment output against frozen corpus oracle."""
from pathlib import Path
import json
from temporal_review import canonical
H=Path(__file__).parent
outputs=json.loads((H/'s3_outputs.json').read_text())
summary={};identities={}
def key(field,c):return (field,c.get('title'),json.dumps(c['value'],sort_keys=True),c['url'])
for variant,epochs in outputs.items():
 for epoch,companies in epochs.items():
  expected=json.loads((H/f'expected-epoch{epoch}.json').read_text())['companies']
  units=correct=fields=unsupported=dates=0;lost=[];rows=[];identities[variant,epoch]=set()
  for domain,actual in companies.items():
   units+=actual['units'];got=want=0
   for name,f in actual['fields'].items():
    target=expected[domain]['fields'][name]
    lookup={key(name,c):c for c in target['candidates']}
    for c in f['candidates']:
     k=key(name,c);same=k in lookup and canonical(c)==canonical(lookup[k])
     correct+=same;got+=same;unsupported+=not same
     if same:identities[variant,epoch].add((domain,k))
    missing=set(lookup)-{key(name,c) for c in f['candidates']};lost.extend((domain,k) for k in missing)
    want+=len(lookup)
    fields+=f['value'] is not None and canonical(f)==canonical(target)
   # Version dates must agree with the independently parsed candidate metadata.
   for v in actual['versions']:
    for c in v['candidates']:
     dates+=c['true_from']!=v['true_from']
   rows.append(dict(domain=domain,units=actual['units'],correct_candidates=got,expected_candidates=want))
  summary[f'{variant}/{epoch}']=dict(units=units,correct_candidates=correct,correct_fields=fields,
    lost=lost,unsupported_or_wrong_metadata=unsupported,version_date_mismatches=dates,
    units_per_correct_field_local_proxy=units/fields,units_per_correct_candidate_local_proxy=units/correct,companies=rows)
checks={epoch:identities['A',epoch]<=identities['B',epoch] for epoch in ('0','1')}
(H/'efficiency-score.json').write_text(json.dumps(dict(candidate_sha='b6aafe5476ff7286f4f553bdd503f63143dcb491',summary=summary,no_baseline_outcome_loss=checks),indent=2)+'\n')
print(json.dumps({k:{x:v[x] for x in ('units','correct_candidates','correct_fields','unsupported_or_wrong_metadata')} for k,v in summary.items()},indent=2))
assert all(checks.values()) and all(v['unsupported_or_wrong_metadata']==0 and v['version_date_mismatches']==0 for v in summary.values())
