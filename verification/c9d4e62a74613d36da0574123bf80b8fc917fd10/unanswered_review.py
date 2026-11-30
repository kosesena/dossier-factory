"""C05 actual unchanged container, unanswered HTTP calls, external90s watchdog."""
from pathlib import Path
from types import SimpleNamespace
import json,time,urllib.request
from http_base import Review
H=Path(__file__).parent
r=Review(SimpleNamespace(service='http://127.0.0.1:18827',mock='http://127.0.0.1:18822',expected=str(H/'expected-epoch0.json'),out=str(H/'unanswered.json'),sha='c9d4e62a74613d36da0574123bf80b8fc917fd10'))
try:
 r.reset();started=time.monotonic();r.expect('POST','/dossiers',202,{'domain':'budget-lab.test'},key='unanswered')
 dossier=r.terminal('budget-lab.test',timeout=90);elapsed=time.monotonic()-started
 calls=json.load(urllib.request.urlopen('http://127.0.0.1:18826/log'))
 r.record('§8/C05','unanswered terminates failed',dossier['state']=='failed',dossier['state'])
 r.record('§8/C05','waits at least30seconds',elapsed>=30,elapsed)
 r.record('§8/C05','external watchdog90seconds',elapsed<90,elapsed)
 r.record('§9/C05','unanswered calls fully charged externally',dossier['spent_units']==sum(c['cost'] for c in calls)==36,{'spent':dossier['spent_units'],'external':sum(c['cost'] for c in calls)})
 r.record('§9/C05','unanswered remains<=80',dossier['spent_units']<=80)
 r.artifacts={'elapsed':elapsed,'calls':calls,'dossier':dossier}
finally:r.save()
