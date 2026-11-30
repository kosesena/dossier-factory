"""S18 discovery/budget diagnosis of observed missing candidate; no product edits."""
import json,urllib.request
from pathlib import Path
from types import SimpleNamespace
from sample_review import Stage4Review
from lineage_oracle import investor_support
H=Path(__file__).resolve().parent
r=Stage4Review(SimpleNamespace(service='http://127.0.0.1:19071',mock='http://127.0.0.1:19072',audit='http://127.0.0.1:19073',expected=str(H/'expected-epoch0.json'),out=str(H/'holdback.json'),sha='c5f409a582b17aa3c9957c5e00a7b0e40a66a16a'))
domain='brightwater-labs.test';url='https://b2b-catalogue.test/brightwater-labs'
try:
    r.reset();_,dossier,elapsed=r.build(domain);calls=r.calls();wire=r.audit()
    returned=[x for x in wire if url in x.get('returned_urls',[])]
    loaded=[x for x in wire if x['path'].endswith('/extract') and x.get('body',{}).get('url')==url]
    r.record('S18 diagnostic','discovery trace recorded',True,{'returned':bool(returned),'sources':[{'path':x['path'],'body':x['body']} for x in returned]})
    r.record('S18 diagnostic','candidate did not render page',not loaded)
    units=sum(c['cost'] for c in calls)
    r.record('S18 diagnostic','three units remain after build',80-units>=3,units)
    # Independent diagnostic read, AFTER recording candidate spending. This request
    # is not a service call and is excluded from its measurements.
    template=next(x for x in wire if x['path'].endswith('/extract') and x.get('body',{}).get('render') is True)
    body={**template['body'],'url':url}
    req=urllib.request.Request(r.args.mock+template['path'],data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer local'})
    with urllib.request.urlopen(req,timeout=5) as response:diagnostic=json.load(response)
    texts=[x for x in diagnostic.get('data',{}).values() if isinstance(x,str)]
    expected=dict(url=url,value='Diagnostic Capital',excerpt='Brightwater Labs investors include Diagnostic Capital.')
    r.record('S18 diagnostic','actual browser text supports missing investor',any(expected['excerpt'] in text for text in texts) and expected['value'] in investor_support(domain,expected['excerpt']))
    present=any(c['url']==url and c['value']==expected['value'] for c in dossier['fields']['investors']['candidates'])
    r.record('S2 Candidates / completeness rule','conditional reached-evidence requirement',not returned or present,{'candidate_present':present,'units':units,'returned':bool(returned),'expected_candidate':expected,'classification':'discovery coverage note' if not returned else 'reached evidence'})
    r.artifacts={'dossier':dossier,'candidate_calls':calls,'candidate_wire':wire,'candidate_units':units,'elapsed_seconds':elapsed,'diagnostic_after_build':{'request':body,'browser_texts':texts,'excluded_from_candidate_spend':True}}
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
