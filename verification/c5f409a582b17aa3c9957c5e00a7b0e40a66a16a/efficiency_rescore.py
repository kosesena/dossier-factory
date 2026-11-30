"""Re-score unchanged saved runs; normalize equivalent publication timestamp offsets."""
import json,shutil
from pathlib import Path
from lineage_oracle import choose,FIELDS
from temporal_review import canonical
from selection_oracle import timestamp
H=Path(__file__).resolve().parent
source=H/'efficiency.json';saved=H/'efficiency-initial-timestamp-comparison.json'
if not saved.exists():shutil.copy2(source,saved)
d=json.loads(saved.read_text());rows=[r for r in d['checks'] if 'external reservations/cap/time' in r['check']]
expected={str(e):json.loads((H/f'expected-epoch{e}.json').read_text()) for e in (0,1)}
def identity(c):return (c.get('title'),json.dumps(c['value'],sort_keys=True),c['url'],c['origin'])
for variant,runs in d['runs'].items():
    total_correct=total_candidates=0
    for at,run in runs.items():
        epoch,domain=at.split('/',1);correct=candidates=0
        for field in FIELDS:
            actual=run['fields'][field];wanted=expected[epoch]['companies'][domain]['fields'][field]
            available={identity(c):c for c in wanted['candidates']};supported=True
            for c in actual['candidates']:
                match=available.get(identity(c))
                ok=match is not None and all(c[k]==match[k] for k in ('excerpt','kind','true_from')) and timestamp(c['published_at'])==timestamp(match['published_at'])
                rows.append(dict(check=variant+'/'+at+'/'+field+' independent supported metadata',ok=ok));candidates+=int(ok);supported &= ok
            recomputed=choose([dict(field=field,**c) for c in actual['candidates']],field);recomputed.pop('corroborated_since',None)
            ranked=canonical(actual)==canonical(recomputed);rows.append(dict(check=variant+'/'+at+'/'+field+' independent rank',ok=ranked))
            correct+=int(supported and ranked and actual['value'] is not None and canonical(actual['value'])==canonical(wanted['value']))
        run.update(correct_fields=correct,correct_candidates=candidates);total_correct+=correct;total_candidates+=candidates
    d['summary'][variant].update(correct_fields=total_correct,correct_candidates=total_candidates,units_per_correct_field=d['summary'][variant]['units']/total_correct)
d['checks']=rows;d['reviewer_correction']='Initial scorer compared equivalent Z and +00:00 publication strings literally. Saved runs unchanged; timestamp instants now compared. Initial scoring preserved separately.'
source.write_text(json.dumps(d,indent=2)+'\n')
print(json.dumps({'summary':d['summary'],'checks':len(rows),'failed':sum(not r['ok'] for r in rows)}))
