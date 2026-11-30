"""C07 acceptedS1 export during failed/fresh/refresh builds; old tokens and retries."""
from types import SimpleNamespace
from pathlib import Path
import time
from http_base import Review
from upgrade_review import imported_candidates
from selection_oracle import select
H=Path(__file__).parent
common=dict(mock='http://127.0.0.1:18822',expected=str(H/'expected-epoch0.json'),out=str(H/'upgrade-states.json'),sha='c9d4e62a74613d36da0574123bf80b8fc917fd10')
old=Review(SimpleNamespace(service='http://127.0.0.1:18824',**common));new=Review(SimpleNamespace(service='http://127.0.0.1:18821',**common))
try:
 old.reset();new.token=old.token
 _,ready,_=old.build('brightwater-labs.test');old.fault('error');old.build('mosaic-freight.test')
 old.fault('delay',2)
 refresh=old.expect('POST','/dossiers/brightwater-labs.test/refresh',202,key='upgrade-active-refresh')
 create=old.expect('POST','/dossiers',202,{'domain':'windrush-bakery.test'},key='upgrade-active-create')
 snap=old.request('GET','/_test/export',token=False)[1]
 new.expect('POST','/_test/import',204,snap,token=False)
 bright=new.expect('GET','/dossiers/brightwater-labs.test',200)
 new.record('§10/S2 upgrade','refresh snapshot keeps last ready build',bright['state']=='ready' and bright['researched_at']==ready['researched_at'] and bright['spent_units']==ready['spent_units'])
 for field,x in ready['fields'].items():new.record('D2-4',field+' refresh snapshot candidates',bright['fields'][field]==select(imported_candidates(x,ready['researched_at'])))
 for domain in ('mosaic-freight.test','windrush-bakery.test'):
  d=new.expect('GET','/dossiers/'+domain,200);new.record('§10',domain+' failed/first-building imports failed unknown',d['state']=='failed' and all(f['value'] is None and f['candidates']==[] for f in d['fields'].values()))
 new.record('§10','active refresh original response replay',new.expect('POST','/dossiers/brightwater-labs.test/refresh',200,key='upgrade-active-refresh')==refresh)
 new.record('§10','active create original response replay',new.expect('POST','/dossiers',200,{'domain':'windrush-bakery.test'},key='upgrade-active-create')==create)
 # Stop source work before examining destination inactivity.
 old.reset();before=len(new.calls());time.sleep(.4);new.record('§10','destination upgrade/replays no provider calls',len(new.calls())==before)
finally:new.save()
