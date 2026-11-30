"""T06 request-clock binding and failed-build historical spending, actual HTTP."""
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlencode
import json,time,urllib.request
from http_base import Review
from temporal_review import canonical
H=Path(__file__).parent;sha='39d972cf0076a928027a215937198aa13d53f0d0'
r=Review(SimpleNamespace(service='http://127.0.0.1:18921',mock='http://127.0.0.1:18922',expected=str(H/'expected-temporal.json'),out=str(H/'temporal-limits.json'),sha=sha))
try:
 r.reset();r.fault('delay',.5)
 r.expect('POST','/dossiers',202,{'domain':'timeline-lab.test'},key='clock-bound')
 r.expect('POST','/_test/clock',204,{'now':'2026-03-02T09:00:00Z'},token=False)
 ready=r.terminal('timeline-lab.test',30)
 r.record('S3 D3-2','request time survives clock advance',ready['researched_at']=='2026-03-01T09:00:00+00:00' or ready['researched_at']=='2026-03-01T09:00:00Z',ready['researched_at'])
 a=r.expect('GET','/dossiers/timeline-lab.test?as_of=2026-03-01T11:00:00+02:00',200)
 b=r.expect('GET','/dossiers/timeline-lab.test?'+urlencode({'as_of':'2026-03-01T11:00:00+02:00'}),200)
 r.record('S3 as_of','literal plus and encoded offset equivalent',canonical(a)==canonical(b)==canonical(ready))
 good=r.expect('GET','/_test/export',200,token=False);old_history=r.expect('GET','/dossiers/timeline-lab.test/history',200);old_feed=r.expect('GET','/changes',200)
 slow=Review(SimpleNamespace(service='http://127.0.0.1:18943',mock=r.args.mock,expected=r.args.expected));slow.token=r.token
 slow.expect('POST','/_test/import',204,good,token=False)
 slow.expect('POST','/_test/clock',204,{'now':'2026-03-02T09:00:00Z'},token=False)
 logged=len(json.load(urllib.request.urlopen('http://127.0.0.1:18942/log')))
 started=time.monotonic();slow.expect('POST','/dossiers/timeline-lab.test/refresh',202,key='failed-spend')
 failed=slow.terminal('timeline-lab.test',90)
 calls=json.load(urllib.request.urlopen('http://127.0.0.1:18942/log'))[logged:];cost=sum(c['cost'] for c in calls)
 before=slow.expect('GET','/dossiers/timeline-lab.test?as_of=2026-03-01T09:00:00Z',200)
 after=slow.expect('GET','/dossiers/timeline-lab.test?as_of=2026-03-02T09:00:00Z',200)
 r.record('S3 as_of/§8','failed refresh adds external charge to current',failed['state']=='failed' and failed['spent_units']==ready['spent_units']+cost,{'before':ready['spent_units'],'after':failed['spent_units'],'new_cost':cost})
 r.record('S3 as_of','failed refresh historical charges at boundary',before['spent_units']==ready['spent_units'] and after['spent_units']==ready['spent_units']+cost)
 r.record('S3 History/Changes','failed build adds no history/feed',slow.expect('GET','/dossiers/timeline-lab.test/history',200)==old_history and slow.expect('GET','/changes',200)==old_feed)
 r.record('S3 as_of','failed refresh retains ready fields',canonical(after['fields'])==canonical(ready['fields']))
 r.artifacts={'ready':ready,'failed':failed,'before':before,'after':after,'new_calls':calls,'failed_elapsed':time.monotonic()-started}
 r.rows.extend(slow.rows)
finally:r.save()
