"""C03/C04: finite independent import/ranking and atomic invalid-state checks."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from http_base import Review as Stage2Review
from selection_oracle import select

HERE=Path(__file__).parent
args=SimpleNamespace(service='http://127.0.0.1:18821',mock='http://127.0.0.1:18822',audit='http://127.0.0.1:18823',expected=str(HERE/'expected-epoch0.json'),out=str(HERE/'state.json'),sha='5b760f1c1bfafd804f77ca4b32861a322263be43')
r=Stage2Review(args)
r.reset();r.build('quillmate.test')
original=r.request('GET','/_test/export',token=False)[1]

def candidate(value='Dana Ruiz',url='https://quillmate.test/about',provider='nimble',kind='own',published='2026-01-01T00:00:00+00:00'):
    return dict(value=value,url=url,provider=provider,kind=kind,published_at=published,retrieved_at=original['state']['dossiers'][0]['researched_at'],excerpt='Quillmate CEO: '+str(value)+'.')

# A controlled valid model supplies a nonempty field; sample Quillmate has no CEO.
original['state']['dossiers'][0]['fields']['ceo']=select([candidate(),candidate('Sam Ortiz',url='https://news.test/q',kind='news')])

cases={
 'authority':[candidate(kind='aggregator'),candidate('Sam Ortiz',url='https://z.test/a',kind='news'),candidate('Alex Kim',url='https://z.test/b',kind='filing')],
 'recency-offset':[candidate(published='2026-01-01T03:00:00+02:00'),candidate('Sam Ortiz',url='https://a.test/a',published='2026-01-01T00:30:00+00:00')],
 'missing-publication':[candidate(published=None),candidate('Sam Ortiz',url='https://z.test/a')],
 'equal-instant-url':[candidate(url='https://z.test/a'),candidate('Sam Ortiz',url='https://a.test/a',published='2026-01-01T02:00:00+02:00')],
 'provider':[candidate(v,provider=p) for p,v in zip(['browserbase','kernel','tavily','nimble'],['Alex Kim','Sam Ortiz','Robin Reed','Dana Ruiz'])],
 'string-value':[candidate(v) for v in ['Sam Ortiz','Dana Ruiz']],
 'equal-values':[candidate(url='https://a.test/a'),candidate(url='https://b.test/a',kind='news')],
 'imported-null-kind':[candidate(kind=None),candidate('Sam Ortiz',url='https://z.test/a',kind='news')],
 'none':[],
}
try:
    for label,candidates in cases.items():
        doc=deepcopy(original);f=select(candidates);doc['state']['dossiers'][0]['fields']['ceo']=f
        status,_,_=r.request('POST','/_test/import',doc,token=False)
        r.record('S2 selection/§10',label+' valid independently-ranked import',status==204,status)
        got=r.request('GET','/dossiers/quillmate.test')[1]
        r.record('S2 selection/§10',label+' persisted exact independent selection',got['fields']['ceo']==f)
    r.expect('POST','/_test/import',204,original,token=False)
    base=original['state']['dossiers'][0]['fields']['ceo']
    mutations={
      'provider':lambda f:f['candidates'][0].update(provider='unknown'),
      'kind':lambda f:f['candidates'][0].update(kind='blog'),
      'empty-excerpt':lambda f:f['candidates'][0].update(excerpt=''),
      '501-excerpt':lambda f:f['candidates'][0].update(excerpt='x'*501),
      'bad-publication':lambda f:f['candidates'][0].update(published_at='bad-date'),
      'bad-retrieval':lambda f:f['candidates'][0].update(retrieved_at='bad-date'),
      'other-build-retrieval':lambda f:f['candidates'][0].update(retrieved_at='2026-02-01T00:00:00+00:00'),
      'selected-type':lambda f:f['candidates'][0].update(selected=1),
      'status-inconsistent':lambda f:f.update(status='unknown'),
      'value-inconsistent':lambda f:f.update(value='Wrong Person'),
      'rank-inconsistent':lambda f:f['candidates'].reverse(),
    }
    for label,mutation in mutations.items():
        doc=deepcopy(original);f=doc['state']['dossiers'][0]['fields']['ceo'];mutation(f)
        if doc==original:continue
        status,body,_=r.request('POST','/_test/import',doc,token=False)
        r.record('§10/S2 Candidates',label+' invalid rejected',status==422,status)
        r.record('§10',label+' rejection atomic',r.request('GET','/_test/export',token=False)[1]==original)
        r.expect('POST','/_test/import',204,original,token=False)
    # Duplicate field/value/page violates D2-2 even if selected/status/citations agree.
    doc=deepcopy(original);f=doc['state']['dossiers'][0]['fields']['ceo']
    f.update(select(f['candidates']+[deepcopy(f['candidates'][0])]))
    status,_,_=r.request('POST','/_test/import',doc,token=False)
    r.record('§10/S2 Candidates/D2-2','duplicate field/value/page rejected',status==422,status)
    r.record('§10','duplicate import atomic',r.request('GET','/_test/export',token=False)[1]==original)
    r.artifacts['duplicate']={'status':status,'field':f}
    r.expect('POST','/_test/import',204,original,token=False)
    for provider in ('kernel','browserbase'):
        doc=deepcopy(original);c=candidate(provider=provider,kind=None)
        doc['state']['dossiers'][0]['fields']['ceo']=select([c])
        status,_,_=r.request('POST','/_test/import',doc,token=False)
        r.record('§10/S2 imported kind',provider+' null-kind rejected',status==422,status)
        r.record('§10',provider+' null-kind atomic',r.request('GET','/_test/export',token=False)[1]==original)
    for field,value,wrong in [('founded_year',2014,2014.0),('funding_total',1,True)]:
        doc=deepcopy(original);c=candidate(value);c['excerpt']='Quillmate was founded in 2014.' if field=='founded_year' else 'Quillmate raised $1.'
        doc['state']['dossiers'][0]['fields'][field]=select([c])
        r.expect('POST','/_test/import',204,doc,token=False)
        positive=deepcopy(doc);doc['state']['dossiers'][0]['fields'][field]['value']=wrong
        status,_,_=r.request('POST','/_test/import',doc,token=False)
        r.record('§10/S1§4',field+' wrong JSON type rejected',status==422,status)
        r.record('§10',field+' wrong JSON type atomic',r.request('GET','/_test/export',token=False)[1]==positive)
        r.expect('POST','/_test/import',204,original,token=False)
    # D2-11 J3: valid integer candidate first; then float candidate, field still integer.
    doc=deepcopy(original);c=candidate(2014);c['excerpt']='Quillmate was founded in 2014.'
    doc['state']['dossiers'][0]['fields']['founded_year']=select([c])
    r.expect('POST','/_test/import',204,doc,token=False)
    positive=deepcopy(doc)
    doc['state']['dossiers'][0]['fields']['founded_year']['candidates'][0]['value']=2014.0
    status,body,_=r.request('POST','/_test/import',doc,token=False)
    r.record('D2-11/§10','J3 float candidate rejected422',status==422 and body.get('error',{}).get('code')=='validation_failed',status)
    r.record('D2-11/§10','J3 atomic rejection',r.request('GET','/_test/export',token=False)[1]==positive)
finally:r.save()
