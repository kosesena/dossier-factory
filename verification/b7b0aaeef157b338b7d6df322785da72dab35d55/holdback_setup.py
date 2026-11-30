"""Controlled S03/S18 fixture: returned static-empty page with browser-only investor."""
import ast,json,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
source=Path('/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample')
company=json.loads(next(source.glob('*brightwater*')).read_text())
company['pages']=[p for p in company['pages'] if 0 in p['epochs']]
for p in company['pages']:
    p['epochs']=[0]
    if p['url']=='https://b2b-catalogue.test/brightwater-labs':
        p['static_text']=p['text'];p['text']+='\nBrightwater Labs investors include Diagnostic Capital.'
folder=H/'holdback-corpus';folder.mkdir(exist_ok=True)
(folder/'brightwater-labs.test.json').write_text(json.dumps(company,indent=2)+'\n')
# Reuse the exact ledger-aware launcher without executing extra_setup's launch list.
tree=ast.parse((H/'extra_setup.py').read_text());func=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='launch')
import time,urllib.request
ledger=json.loads((H/'owned-resources.json').read_text())
exec(compile(ast.Module(body=[func],type_ignores=[]),'extra_setup.launch','exec'))
name='s4-verify-r3-holdbackweb'
cid=subprocess.check_output(['docker','run','-d','--name',name,'--network',ledger['network'],'--network-alias','holdbackweb','-p','19072:8080','-e','MOCK_ADMIN_TOKEN=local-admin','-v',str(folder)+':/data/corpus:ro','dossier-web'],text=True).strip()
ledger['containers'].append(dict(name=name,id=cid,port=19072));(H/'owned-resources.json').write_text(json.dumps(ledger,indent=2)+'\n')
audit=(H/'audit_proxy.py').read_text().replace("('web','sampleweb',","('web','sampleweb','holdbackweb',")
(H/'holdback_audit.py').write_text(audit)
launch('holdbackaudit',19073,'python:3.12-slim',mount=str(H/'holdback_audit.py')+':/audit.py:ro',alias='holdbackaudit',command=('python','/audit.py','--upstream','http://holdbackweb:8080'))
launch('holdback',19071,'s4-verify-r3',provider='holdbackaudit')
