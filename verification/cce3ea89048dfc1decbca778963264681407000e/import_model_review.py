"""T08/D3-8 finite semantic import matrix; independent oracle reconstructs valid controls.
No full export/auth state is persisted. All mutations are one relationship at a time.
"""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from http_base import Review
from temporal_oracle import Timeline
H=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:18921',mock='http://127.0.0.1:18922',expected=str(H/'expected-temporal.json')))
domain='timeline-lab.test'
def dossier(doc):return doc['state']['dossiers'][0]
def firstfield(doc):return dossier(doc)['builds'][0]['fields']['ceo']
def firstpage(doc):return dossier(doc)['builds'][0]['versions'][0]
def setfield(obj,key,value):obj[key]=value
cases=[]
for key,value in [('from','Bogus City'),('to','Bogus City'),('type','initial'),('true_from','1900-01-01'),('learned_at','2099-01-01T00:00:00Z')]:
    cases.append(('feed '+key,lambda d,k=key,v=value:setfield(d['state']['changes'][0],k,v)))
cases += [
    ('missing feed',lambda d:d['state']['changes'].pop()),
    ('duplicate feed',lambda d:d['state']['changes'].append({**d['state']['changes'][-1],'seq':999})),
    ('duplicate seq',lambda d:setfield(d['state']['changes'][1],'seq',d['state']['changes'][0]['seq'])),
    ('field value selection',lambda d:setfield(firstfield(d),'value','Bogus Person')),
    ('candidate first learned',lambda d:setfield(firstfield(d)['candidates'][0],'learned_at','2099-01-01T00:00:00Z')),
    ('candidate retrieval time',lambda d:setfield(firstfield(d)['candidates'][0],'retrieved_at','2099-01-01T00:00:00Z')),
    ('history learned time',lambda d:setfield(dossier(d)['history']['ceo'][0],'learned_at','2099-01-01T00:00:00Z')),
    ('history selected value',lambda d:setfield(dossier(d)['history']['ceo'][0],'value','Bogus Person')),
    ('missing history',lambda d:dossier(d)['history']['ceo'].pop()),
    ('duplicate page',lambda d:dossier(d)['builds'][0]['versions'].append(deepcopy(firstpage(d)))),
    ('duplicate page candidate',lambda d:firstpage(d)['candidates'].append(deepcopy(firstpage(d)['candidates'][0]))),
    ('mixed page true_from',lambda d:setfield(firstpage(d)['candidates'][0],'true_from','1900-01-01')),
    ('page true_from',lambda d:setfield(firstpage(d),'true_from','1900-01-01')),
]
artifacts={}
try:
    r.reset()
    for i in range(2):
        r.expect('POST','/_mock/epoch',204,{'epoch':i},admin=True,token=False)
        r.expect('POST','/_test/clock',204,{'now':f'2026-03-0{i+1}T09:00:00Z'},token=False)
        r.expect('POST',f'/dossiers/{domain}/refresh' if i else '/dossiers',202,None if i else {'domain':domain},key=str(i));r.terminal(domain,30)
    good=r.expect('GET','/_test/export',200,token=False)
    r.expect('POST','/_test/import',204,good,token=False)
    for label,mutate in cases:
        bad=deepcopy(good);mutate(bad)
        status,body,_=r.request('POST','/_test/import',bad,token=False)
        r.record('§10/S3-F2',label+' rejects',status==422 and body.get('error',{}).get('code')=='validation_failed',{'status':status})
        r.record('§10',label+' atomic',r.request('GET','/_test/export',token=False)[1]==good)
        if status!=422:r.expect('POST','/_test/import',204,good,token=False)
    # D3-8 valid imported build-order lineage. The public clock cannot move backwards;
    # this is a synthetic import-model control, not a claim about that endpoint.
    control=deepcopy(good);d=dossier(control);model=Timeline(domain)
    pages=deepcopy(d['builds'][0]['versions']);times=['2026-04-01T00:00:00Z','2026-03-01T00:00:00Z']
    builds=[]
    for time in times:
        model.add(time,pages,38)
        builds.append({'time':time,'outcome':'ready','spent_units':38,'versions':deepcopy(pages),'fields':deepcopy(model.current)})
    d.update(builds=builds,history=deepcopy(model.history));control['state']['changes']=deepcopy(model.feed)
    r.expect('POST','/_test/import',204,control,token=False)
    r.record('D3-8','first build order lineage valid despite reversed timestamps',r.request('GET','/_test/export',token=False)[1]==control)
    current=r.expect('GET','/dossiers/'+domain,200)
    r.record('D3-8','candidate first learned later than current build time retained',all(c['learned_at']==times[0] and c['retrieved_at']==times[1] for f in current['fields'].values() for c in f['candidates']))
    artifacts['reversed_build_times']={'times':times,'field_learned':current['fields']['ceo']['learned_at'],'candidate_learned':current['fields']['ceo']['candidates'][0]['learned_at']}
finally:
    (H/'import-model.json').write_text(json.dumps({'candidate_sha':'cce3ea89048dfc1decbca778963264681407000e','checks':r.rows,'artifacts':artifacts},indent=2)+'\n')
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
