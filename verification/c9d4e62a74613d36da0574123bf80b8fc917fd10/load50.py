"""C05: 50 distinct concurrent builds, bounded30s, unchanged CPU2/mem3GiB service."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import json,time
from api_review import Stage2Review
from selection_oracle import select,value_key
from support_oracle import supported,collapse,prose
H=Path(__file__).parent
args=SimpleNamespace(service='http://127.0.0.1:18821',mock='http://127.0.0.1:18822',audit='http://127.0.0.1:18823',expected=str(H/'expected-epoch0.json'),out=str(H/'load50.json'),sha='c9d4e62a74613d36da0574123bf80b8fc917fd10')
class DirectReview(Stage2Review):
 def citation_checks(self,domain,dossier,calls):
    correct=total=0
    for field,f in dossier['fields'].items():
        wanted=self.expected['companies'][domain][field]
        identity=lambda c:(value_key(c['value']),c['url'])
        complete={identity(c) for c in f['candidates']}=={identity(c) for c in wanted['candidates']}
        valid=all(supported(domain,field,c['excerpt'])==c['value'] and any(call['method']=='extract' and call['status']==200 and call['cost']==3 and any(s['url']==c['url'] and collapse(c['excerpt']) in collapse(prose(s['text'])) for s in call['served']) for call in calls) for c in f['candidates'])
        ranked=f==select(f['candidates'])
        self.record('S2 Candidates',domain+'/'+field+' complete/browser-proven/ranked',complete and valid and ranked)
        correct+=int(complete and valid and ranked and f['value'] is not None)
        total+=len(f['candidates']) if valid else 0
    self.candidate_count=total
    return correct
r=DirectReview(args)
try:
 for delay in (0,.9):
    r.reset()
    if delay:r.fault('delay',delay)
    domains=sorted(r.expected['companies'])+[f'verify-unknown-{i}.test' for i in range(38)]
    def create(domain):
        start=time.monotonic();status,body,elapsed=r.request('POST','/dossiers',{'domain':domain},key=domain)
        return domain,start,status,elapsed
    with ThreadPoolExecutor(max_workers=50) as pool:created=list(pool.map(create,domains))
    starts={d:t for d,t,_,_ in created};terminal={};deadline=min(starts.values())+30
    while len(terminal)<50 and time.monotonic()<deadline:
        status,body,_=r.request('GET','/dossiers?limit=200');assert status==200
        now=time.monotonic()
        for d in body['dossiers']:
            if d['state']!='building' and d['domain'] not in terminal:terminal[d['domain']]=now-starts[d['domain']]
        if len(terminal)<50:time.sleep(.05)
    with ThreadPoolExecutor(max_workers=50) as pool:dossiers=list(pool.map(lambda d:r.request('GET','/dossiers/'+d)[1],domains))
    calls=r.calls();correct=candidates=0
    for dossier in dossiers:
        if dossier['domain'] in r.expected['companies']:
            correct+=r.citation_checks(dossier['domain'],dossier,calls);candidates+=r.candidate_count
        else:r.record('§4',dossier['domain']+' no unsupported field',all(f['value'] is None for f in dossier['fields'].values()))
    metrics={'delay':delay,'completed':len(terminal),'max_build_seconds':max(terminal.values(),default=0),'build_seconds':terminal,'max_post_seconds':max(x[3] for x in created),'post_statuses':[x[2] for x in created],'correct_fields':correct,'correct_candidates':candidates,'external_units':sum(c['cost'] for c in calls),'dossier_units':sum(d['spent_units'] for d in dossiers),'max_build_units':max(d['spent_units'] for d in dossiers)}
    r.record('§8/G5',f'50distinct delay{delay} all<=10s',len(terminal)==50 and max(terminal.values())<=10,metrics)
    r.record('§2',f'50distinct delay{delay} POST all202<=5s',all(x[2]==202 and x[3]<=5 for x in created))
    r.record('S2 Candidates',f'50distinct delay{delay} full sample',correct==69 and candidates==101,metrics)
    r.record('§9',f'50distinct delay{delay} spend reconciles',metrics['external_units']==metrics['dossier_units'] and metrics['max_build_units']<=80,metrics)
    r.artifacts[str(delay)]={'metrics':metrics,'dossiers':dossiers,'calls':calls,'wire':r.audit()};r.save()
finally:r.save()
