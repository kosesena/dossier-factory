"""Pure version-rule sensitivity: pass intact code, detect one null replacement fault."""
from pathlib import Path
import importlib, json, shutil, sys, tempfile, types
from temporal_oracle import Timeline, page_version

H=Path(__file__).parent
source=Path(sys.argv[1] if len(sys.argv)>1 else '/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s3-r1/stage-3')/'app'/'research'
model=Timeline('temporal-check.test')
pages=[page_version('temporal-check.test','https://temporal-check.test/a',
       'Kind: own\nEffective: 2025-01-01\n\nTemporal Check CEO is Dana Ruiz.')]
model.add('2026-01-01T00:00:00Z',pages,3)
empty={'url':pages[0]['url'],'true_from':None,'candidates':[]}
model.add('2026-02-01T00:00:00Z',[empty],3)
expected=model.values('2025-02-01','2026-03-01T00:00:00Z')
outputs={}
with tempfile.TemporaryDirectory(prefix='temporal-fault-',dir=H) as tmp:
    root=Path(tmp)
    for name,fault in [('control',False),('fault',True)]:
        dst=root/name;shutil.copytree(source,dst)
        if fault:
            path=dst/'versions.py';text=path.read_text()
            old='kept = [] if start is None else ['
            assert text.count(old)==1
            path.write_text(text.replace(old,'kept = list(left.get(version["url"], ())) if start is None else ['))
        pkg=types.ModuleType(name);pkg.__path__=[str(dst)];sys.modules[name]=pkg
        module=importlib.import_module(name+'.versions')
        outputs[name]=module.values_at([*pages,empty],'2025-02-01')
results={'candidate_sha':'b6aafe5476ff7286f4f553bdd503f63143dcb491','mode':'pure-module disposable-copy, not HTTP',
         'control_pass':outputs['control']==expected,'fault_detected':outputs['fault']!=expected,
         'expected':expected,'observed':outputs}
(H/'temporal-sensitivity.json').write_text(json.dumps(results,indent=2)+'\n')
assert results['control_pass'] and results['fault_detected']
print('PASS intact null replacement; detected retained-old-version fault')
