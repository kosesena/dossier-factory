"""Independent D4-11 engine->record->SQLite->import control; no provider timing claim."""
import asyncio,json,sys,tempfile
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from app.research.lineage import origin_of
from app.history import record_ready
from app.state import State,Dossier
from app.clock import Clock
from app.storage import Store
from app.snapshot import export_document,import_document
rows=[]
def check(name,ok,actual=None):rows.append(dict(check=name,ok=bool(ok),actual=actual))
async def run():
 for canonical,wanted in [('https://a'+chr(92)+'b.test/x','a'+chr(92)+'b.test'),('https://o.test../x','o.test')]:
  state=State();dossier=Dossier('d-fixture','fixture.test');state.dossiers[dossier.domain]=dossier;versions=[]
  async def unserved(url):return None
  for url in ('https://news.test/a','https://wire.test/b'):
   origin=await origin_of(url,'Canonical: '+canonical+'\n\nFixture CEO: Dana Ruiz.','fixture.test',unserved)
   check('engine derived expected '+url+canonical,origin==wanted,origin)
   c=dict(field='ceo',value='Dana Ruiz',url=url,origin=origin,provider='nimble',excerpt='Fixture CEO: Dana Ruiz.',kind='news',published_at=None,true_from=None)
   versions.append(dict(url=url,true_from=None,candidates=[c]))
  record_ready(state,dossier,'2026-03-01T09:00:00Z',2,versions)
  field=dossier.fields['ceo'];check('record exact source '+canonical,field['origins']==[wanted] and field['corroborated'] is False,{'origins':field['origins'],'corroborated':field['corroborated']})
  with tempfile.TemporaryDirectory() as directory:
   first=Store(Path(directory),Clock());first.replace(state);first._db.close()
   second=Store(Path(directory),Clock());again=second.state
   actual=again.dossiers[dossier.domain].fields['ceo'];check('disk exact source '+canonical,actual['origins']==[wanted] and actual['corroborated'] is False,actual['origins'])
   exported=export_document(again);check('export import exact '+canonical,export_document(import_document(exported))==exported)
   second._db.close()
asyncio.run(run())
Path(sys.argv[2]).write_text(json.dumps({'candidate_sha':'6f3b582e0c670b840b55a1cff2bb2183f99bf5de','checks':rows,'kind':'actual record/SQLite/import with synthetic versions and fake unserved original'},indent=2)+'\n')
print(json.dumps({'checks':len(rows),'failed':[r for r in rows if not r['ok']]}))
