"""T10: real old-stage failed exports and S3 in-flight snapshot controls.
Private exports/tokens are held only in memory. Uses throwaway reviewer instances.
"""
import json,time,urllib.request
from pathlib import Path
from types import SimpleNamespace
from http_base import Review
H=Path(__file__).resolve().parent
def reviewer(port,mock=19032):return Review(SimpleNamespace(service=f'http://127.0.0.1:{port}',mock=f'http://127.0.0.1:{mock}',expected=str(H/'expected-standing.json')))
dest=reviewer(19021,19022);rows=[]
try:
    for stage,port in ((1,19034),(2,19035),(3,19036)):
        old=reviewer(port);old.reset();old.fault('error')
        response=old.expect('POST','/dossiers',202,{'domain':'failed-upgrade.test'},key='failed-upgrade')
        failed=old.terminal('failed-upgrade.test',30)
        old.record('T10 positive','real old service failed',failed['state']=='failed')
        export=old.expect('GET','/_test/export',200,token=False)
        dest.token=old.token;dest.expect('POST','/_test/import',204,export,token=False)
        after=dest.expect('GET','/dossiers/failed-upgrade.test',200)
        dest.record('S3 Upgrades',f'S{stage} failed upgrade keeps state/id/spend',all(after[k]==failed[k] for k in ('dossier_id','state','researched_at','spent_units')) and all(f['value'] is None for f in after['fields'].values()))
        dest.expect('GET','/dossiers/failed-upgrade.test?as_of=2099-01-01T00:00:00Z',404,code='not_found')
        dest.record('S3 Upgrades',f'S{stage} original failed request replay',dest.expect('POST','/dossiers',200,{'domain':'failed-upgrade.test'},key='failed-upgrade')==response)
        own=dest.expect('GET','/_test/export',200,token=False);dest.expect('POST','/_test/import',204,own,token=False)
        dest.record('§10',f'S{stage} failed upgrade own roundtrip',dest.request('GET','/_test/export',token=False)[1]==own)
        rows.extend(old.rows)
    source=reviewer(19045,19022)
    def mode(m):
        req=urllib.request.Request('http://127.0.0.1:19044/_barrier/config',data=json.dumps({'mode':m}).encode(),headers={'Content-Type':'application/json'})
        urllib.request.urlopen(req,timeout=3).close()
    for first in (True,False):
        source.reset();mode('pass');prior=None
        if not first:
            source.expect('POST','/dossiers',202,{'domain':'timeline-lab.test'},key='base');prior=source.terminal('timeline-lab.test',30)
        mode('hold')
        path='/dossiers' if first else '/dossiers/timeline-lab.test/refresh';body={'domain':'timeline-lab.test'} if first else None
        response=source.expect('POST',path,202,body,key='in-flight')
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            current=source.request('GET','/dossiers/timeline-lab.test')[1]
            if current['spent_units']>=(prior['spent_units'] if prior else 0)+35:break
            time.sleep(.01)
        source.record('T10 positive','source independently remains building',current['state']=='building')
        export=source.expect('GET','/_test/export',200,token=False)
        dest.token=source.token;dest.expect('POST','/_test/import',204,export,token=False)
        after=dest.expect('GET','/dossiers/timeline-lab.test',200)
        dest.record('§10 in-flight export',str(first)+' restores prebuild state/units',after['state']==('failed' if first else prior['state']) and after['spent_units']==(0 if first else prior['spent_units']))
        dest.record('§10 in-flight export',str(first)+' restores completed fields',all(f['value'] is None for f in after['fields'].values()) if first else after['fields']==prior['fields'])
        dest.record('§7',str(first)+' original response preserved',dest.expect('POST',path,200,body,key='in-flight')==response)
        # Cancel the source, so no held request can subsequently commit stale state.
        source.expect('POST','/_test/import',204,export,token=False)
    rows.extend(source.rows)
finally:
    rows.extend(dest.rows)
    (H/'export-controls.json').write_text(json.dumps({'candidate_sha':'b7b0aaeef157b338b7d6df322785da72dab35d55','checks':rows},indent=2)+'\n')
print(json.dumps({'checks':len(rows),'failed':[x for x in rows if not x['ok']]}))
