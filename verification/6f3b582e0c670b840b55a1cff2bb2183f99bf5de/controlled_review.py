"""S02/S03/S07/S08 controlled real HTTP lineage and scope checks."""
from types import SimpleNamespace
from pathlib import Path
import json,time
from http_base import Review
from lineage_oracle import Timeline,FIELDS
from temporal_review import canonical
H=Path(__file__).resolve().parent
SHA='6f3b582e0c670b840b55a1cff2bb2183f99bf5de'
allrows=[];artifacts={}
for label,port,mock,expected in [('lineage',19051,19052,'expected-lineage.json'),('scope',19061,19062,'expected-scope.json')]:
 r=Review(SimpleNamespace(service=f'http://127.0.0.1:{port}',mock=f'http://127.0.0.1:{mock}',expected=str(H/expected),out='',sha=SHA))
 r.reset();domain=r.expected['domain'];model=Timeline(domain)
 steps=[r.expected] if label=='lineage' else [r.expected['epochs'][str(i)] for i in (0,1)]
 for epoch,step in enumerate(steps):
    now=f'2026-03-0{epoch+1}T09:00:00Z'
    r.expect('POST','/_mock/epoch',204,{'epoch':epoch},admin=True,token=False)
    r.expect('POST','/_test/clock',204,{'now':now},token=False)
    begin=time.monotonic();before=len(r.calls())
    if epoch==0:r.expect('POST','/dossiers',202,{'domain':domain},key=label)
    else:r.expect('POST',f'/dossiers/{domain}/refresh',202,key=label+str(epoch))
    dossier=r.terminal(domain,30);elapsed=time.monotonic()-begin
    calls=r.calls()[before:];units=sum(c['cost'] for c in calls)
    model.add(now,step['pages'],units)
    for field in FIELDS:
        r.record('S4 lineage/investors/D4-8',f'{label} epoch{epoch} {field} complete',canonical(dossier['fields'][field])==canonical(model.current[field]),dossier['fields'][field],model.current[field])
    r.record('§8/9',f'{label} epoch{epoch} bound',elapsed<=10 and units<=80,{'seconds':elapsed,'units':units})
    r.record('§8/9',f'{label} epoch{epoch} spend',dossier['spent_units']==sum(b['spend'] for b in model.builds))
    versions=r.request('GET','/_test/export',token=False)[1]['state']['dossiers'][0]['builds'][-1]['versions']
    r.record('D4-8',f'{label} epoch{epoch} page versions only evidence',{p['url'] for p in versions}=={p['url'] for p in step['pages']},[p['url'] for p in versions],[p['url'] for p in step['pages']])
    artifacts[f'{label}-{epoch}']={'dossier':dossier,'calls':calls,'page_urls':[p['url'] for p in versions]}
 allrows+=r.rows
(H/'controlled.json').write_text(json.dumps({'candidate_sha':SHA,'checks':allrows,'artifacts':artifacts},indent=2)+'\n')
print(json.dumps({'checks':len(allrows),'failed':[x['check'] for x in allrows if not x['ok']]}))
