"""S14 real accepted S1/S2/S3 sources, independent host-origin/standing replay."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlencode
import hashlib,json
from http_base import Review,FIXTURE
from lineage_oracle import Timeline,FIELDS,host
from selection_oracle import timestamp
from temporal_review import canonical
H=Path(__file__).resolve().parent
common=dict(mock='http://127.0.0.1:19032',expected=str(H/'expected-epoch0.json'))
r=Review(SimpleNamespace(**common,service='http://127.0.0.1:19031',out=str(H/'upgrades.json'),sha='b7b0aaeef157b338b7d6df322785da72dab35d55'))
other=Review(SimpleNamespace(**common,service='http://127.0.0.1:19041'))
def eq(label,a,b):r.record('S4 Upgrades / §10',label,canonical(a)==canonical(b),a,b)
def oldpages(dossier,stage):
    pages={}
    for field in FIELDS[:6]:
        f=dossier['fields'][field]
        found=[dict(value=f['value'],**c,kind=None,published_at=None) for c in f['citations']] if stage==1 else f['candidates']
        for c in found:
            pub=timestamp(c['published_at']);date=pub.date().isoformat() if pub else None
            out={k:deepcopy(c[k]) for k in ('value','url','excerpt','provider','kind','published_at')}
            out.update(field=field,true_from=date,origin=host(c['url']))
            page=pages.setdefault(c['url'],dict(url=c['url'],true_from=date,candidates=[]))
            if out not in page['candidates']:page['candidates'].append(out)
    return list(pages.values())
try:
 for stage,port in ((1,19034),(2,19035),(3,19036)):
    old=Review(SimpleNamespace(**common,service=f'http://127.0.0.1:{port}'))
    old.reset();sources={};originals={};domains=['larkspur-health.test','ferncliff-foods.test']
    for d in domains:
        originals[d]=old.expect('POST','/dossiers',202,{'domain':d},key='source-'+d)
        sources[d]=old.terminal(d,30)
    if stage==3:
        old.expect('POST','/_mock/epoch',204,{'epoch':1},admin=True,token=False)
        old.expect('POST','/_test/clock',204,{'now':'2026-03-02T09:00:00Z'},token=False)
        for d in domains:
            old.expect('POST',f'/dossiers/{d}/refresh',202,key='second-'+d);sources[d]=old.terminal(d,30)
    document=old.request('GET','/_test/export',token=False)[1]
    digest=hashlib.sha256(json.dumps(document,sort_keys=True).encode()).hexdigest()
    before_calls=len(r.calls())
    r.expect('POST','/_test/reset',204,FIXTURE,token=False)
    r.expect('POST','/_test/import',204,document,token=False);r.token=old.token
    models={}
    for d in domains:
        m=Timeline(d)
        if stage<3:m.add(sources[d]['researched_at'],oldpages(sources[d],stage),sources[d]['spent_units'])
        else:
            record=next(x for x in document['state']['dossiers'] if x['domain']==d)
            for b in record['builds']:
                versions=deepcopy(b['versions'])
                for page in versions:
                    for c in page['candidates']:c['origin']=host(c['url'])
                m.add(b['time'],versions,b['spent_units'],b['outcome'])
        models[d]=m
        current=r.expect('GET','/dossiers/'+d,200)
        eq(f'S{stage} independent host origins/standing fields {d}',current['fields'],m.current)
        for key in ('dossier_id','researched_at','spent_units'):eq(f'S{stage} preserves {key} {d}',current[key],sources[d][key])
        eq(f'S{stage} history {d}',r.expect('GET',f'/dossiers/{d}/history',200)['fields'],m.history)
        eq(f'S{stage} replay {d}',r.expect('POST','/dossiers',200,{'domain':d},key='source-'+d),originals[d])
        for instant in ('2026-03-01T09:00:00Z','2026-03-02T09:00:00Z'):
            snap=r.expect('GET',f'/dossiers/{d}?'+urlencode({'as_of':instant}),200)
            eq(f'S{stage} as_of {instant} {d}',snap['fields'],m.snapshot(instant)['fields'])
        for day in ('2020-01-01','2025-06-01','2027-01-01'):
            eq(f'S{stage} values {day} {d}',r.expect('GET',f'/dossiers/{d}/values?true_at={day}',200)['fields'],m.values(day,'2026-03-03T00:00:00Z'))
    if stage==3:eq('S3 feed unchanged',r.expect('GET','/changes?limit=200',200),old.request('GET','/changes?limit=200')[1])
    else:eq('old initial feed empty',r.expect('GET','/changes',200),{'changes':[],'has_more':False})
    eq('upgrade no provider work',len(r.calls()),before_calls)
    saved=r.request('GET','/_test/export',token=False)[1]
    for repeat in range(2):
        other.expect('POST','/_test/import',204,saved,token=False);other.token=r.token
        r.record('§10','separate instance roundtrip identical',other.request('GET','/_test/export',token=False)[1]==saved)
        for d in domains:eq('separate instance public dossier',other.request('GET','/dossiers/'+d)[1],r.request('GET','/dossiers/'+d)[1])
        r.expect('POST','/_test/import',204,other.request('GET','/_test/export',token=False)[1],token=False)
    r.artifacts['stage'+str(stage)]={'source_sha256':digest,'source_dossiers':sources,'independent_fields':{d:m.current for d,m in models.items()}}
    r.rows.extend(old.rows);r.save()
finally:r.save()
print(json.dumps({'checks':len(r.rows),'failed':[x['check'] for x in r.rows if not x['ok']]}))
