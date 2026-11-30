"""T08: valid real export versus one inconsistent temporal relation at a time."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from http_base import Review

ROOT=Path(__file__).resolve().parent
r=Review(SimpleNamespace(service='http://127.0.0.1:18921',mock='http://127.0.0.1:18922',expected=str(ROOT/'expected-temporal.json')))
domain='timeline-lab.test'
try:
    r.reset()
    r.expect('POST','/dossiers',202,{'domain':domain},key='create')
    r.terminal(domain,30)
    r.expect('POST','/_mock/epoch',204,{'epoch':1},admin=True,token=False)
    r.expect('POST','/_test/clock',204,{'now':'2026-03-02T09:00:00Z'},token=False)
    r.expect('POST',f'/dossiers/{domain}/refresh',202,key='refresh')
    r.terminal(domain,30)
    good=r.expect('GET','/_test/export',200,token=False)
    r.expect('POST','/_test/import',204,good,token=False)
    r.record('§10','valid exported temporal state roundtrip',r.request('GET','/_test/export',token=False)[1]==good)
    def feed_from(doc):
        row=doc['state']['changes'][0]
        assert row['field']=='hq_city' and row['from']=='Oslo'
        row['from']='Bogus City'
    def version_date(doc):
        version=doc['state']['dossiers'][0]['builds'][-1]['versions'][0]
        assert version['true_from']=='2025-03-01'
        version['true_from']='1900-01-01'
    def future_learned(doc):
        candidate=doc['state']['dossiers'][0]['builds'][0]['fields']['ceo']['candidates'][0]
        candidate['learned_at']='2099-01-01T00:00:00Z'
    for name,mutate in [('feed from contradicts preceding selected value',feed_from),
                        ('page version date contradicts candidate date',version_date),
                        ('candidate learned later than gathering build',future_learned)]:
        bad=deepcopy(good);mutate(bad)
        status,body,_=r.request('POST','/_test/import',bad,token=False)
        after=r.request('GET','/_test/export',token=False)[1]
        r.record('§10/S3 temporal model',name+' rejected',status==422 and body.get('error',{}).get('code')=='validation_failed' if isinstance(body,dict) else False,{'status':status},422)
        r.record('§10',name+' atomic',after==good)
        r.expect('POST','/_test/import',204,good,token=False)
finally:
    (ROOT/'import-temporal.json').write_text(json.dumps({'candidate_sha':'b6aafe5476ff7286f4f553bdd503f63143dcb491','checks':r.rows},indent=2)+'\n')
print(json.dumps({'checks':len(r.rows),'failed':[x for x in r.rows if not x['ok']]}))
