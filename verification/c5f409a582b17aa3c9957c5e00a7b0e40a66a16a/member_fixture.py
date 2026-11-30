"""S05 D4-6 current membership joins/removals/rejoins, executives and investors."""
from pathlib import Path
import json,subprocess
from prepare import expected,dump
from lineage_oracle import Timeline
H=Path(__file__).resolve().parent;domain='member-lab.test';pages=[]
for epoch in range(7):
    for owner in ('a','b','c','d'):
        lines=[]
        if owner in ('a','b'):lines=['Member Lab CFO: Ana Silva.','Member Lab investor Bluebird Capital.']
        if owner=='c' and epoch in (1,3,5,6) or owner=='d' and epoch in (3,6):lines=['Member Lab CTO: Ben Okafor.','Member Lab investor Atlas Ventures.']
        pages.append(dict(url=f'https://{owner}.test/member',title='Member Lab records',text='\n'.join(lines) or 'Member Lab has no facts on this page.',kind='filing',published_at=None,true_from='2025-01-01',epochs=[epoch],facts={},lineage={'registrant':owner+'.test'}))
company=dict(domain=domain,names=['Member Lab'],pages=pages,research={'nimble':{}})
dump(H/'holdback-corpus'/f'{domain}.json',company)
model=Timeline(domain);sequence=[]
for epoch in range(7):
    now=f'2026-03-{epoch+1:02d}T09:00:00Z';model.add(now,expected(company,epoch)['pages'])
    sequence.append(json.loads(json.dumps(dict(epoch=epoch,time=now,fields=model.current,history=model.history,feed=model.feed,values={day:model.values(day,now) for day in ('2024-12-31','2025-01-01','2025-03-01','2025-07-01')}))))
dump(H/'expected-members.json',dict(domain=domain,sequence=sequence))
for field in ('executives','investors'):
    actual=[x['fields'][field]['corroborated_since'] for x in sequence]
    wanted=['2026-03-01T09:00:00Z',None,'2026-03-01T09:00:00Z','2026-03-04T09:00:00Z','2026-03-01T09:00:00Z',None,'2026-03-07T09:00:00Z']
    assert actual==wanted,(field,actual,wanted)
ledger=json.loads((H/'owned-resources.json').read_text());container=next(c for c in ledger['containers'] if c['name']=='s4-verify-r1-holdbackweb')
subprocess.run(['docker','restart',container['id']],check=True,capture_output=True)
print('Member fixture hand-computed thresholds match independent model; provider restarted.')
