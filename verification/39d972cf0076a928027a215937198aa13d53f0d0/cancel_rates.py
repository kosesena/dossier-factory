"""C05 reset/import cancellation during required repeated 429 waits, provider retries observed for 2.5s; restart bounded to contractual60s."""
from types import SimpleNamespace
from pathlib import Path
import time,subprocess,urllib.request
from http_base import Review,FIXTURE
H=Path(__file__).parent
r=Review(SimpleNamespace(service='http://127.0.0.1:18931',mock='http://127.0.0.1:18932',expected=str(H/'expected-epoch0.json'),out=str(H/'cancel-rates.json'),sha='39d972cf0076a928027a215937198aa13d53f0d0'))
try:
 for action in ('reset','import'):
  r.reset();snapshot=r.request('GET','/_test/export',token=False)[1];r.fault('rate_limit')
  r.expect('POST','/dossiers',202,{'domain':'brightwater-labs.test'},key='cancel-'+action)
  end=time.monotonic()+3
  while len(r.calls())<10 and time.monotonic()<end:time.sleep(.03)
  r.record('C05/§10',action+' first refusal wave observed',len(r.calls())>=10)
  started=time.monotonic()
  r.expect('POST','/_test/'+action,204,FIXTURE if action=='reset' else snapshot,token=False)
  time.sleep(.4);before=len(r.calls());time.sleep(2.1);after=len(r.calls())
  r.record('C05/§10',action+' no provider retries after cancellation',before==after,{'before':before,'after':after})
  current=r.request('GET','/_test/export',token=False)[1]
  r.record('C05/§10',action+' no stale dossier writes',current['state']['dossiers']==[])
  subprocess.run(['docker','kill','s3-verify-r2-sample'],check=True,capture_output=True);subprocess.run(['docker','start','s3-verify-r2-sample'],check=True,capture_output=True)
  restart_started=time.monotonic();deadline=restart_started+60
  while time.monotonic()<deadline:
   try:
    urllib.request.urlopen(r.args.service+'/health',timeout=1).close();break
   except Exception:time.sleep(.1)
  r.record('S3 Restarts/G9',action+' healthy <=60s',time.monotonic()-restart_started<60,time.monotonic()-restart_started)
  durable=r.request('GET','/_test/export',token=False)[1]
  r.record('S3 Restarts',action+' durable after kill',durable==current)
  r.record('C05/§9',action+' refused attempts free',sum(c['cost'] for c in r.calls())==0)
  r.record('Reviewer watchdog',action+' control+observation+restart <75s',time.monotonic()-started<75,time.monotonic()-started)
finally:r.save()
