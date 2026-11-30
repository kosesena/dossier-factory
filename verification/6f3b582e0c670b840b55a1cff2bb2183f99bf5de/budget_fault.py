"""Passing candidate pure control, then one disposable shared-budget admission fault."""
from pathlib import Path
import json,shutil,subprocess
H=Path(__file__).resolve().parent
candidate=H.parents[1]/'candidate-s4-r4/stage-4'
fault=H/'disposable-budget-fault'
assert not fault.exists()
shutil.copytree(candidate,fault)
target=fault/'app/state.py';text=target.read_text()
assert text.count('return not self.closed')==1
target.write_text(text.replace('return not self.closed','return True'))
def run(source,out):
    result=subprocess.run(['docker','run','--rm','--network','none','-v',str(H)+':/review','-v',str(source)+':/candidate:ro','-w','/review','s4-verify-r4','python','budget_rules.py','/candidate','--out',out],capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr
    return json.loads((H/out).read_text())
control=run(candidate,'budget-control.json');broken=run(fault,'budget-fault.json')
assert all(x['ok'] for x in control['checks'])
assert any(not x['ok'] for x in broken['checks'])
result={'candidate_sha':'6f3b582e0c670b840b55a1cff2bb2183f99bf5de','candidate_control_pass':True,'fault_detected':True,'fault':'one condition disables shared-budget admission priority in disposable source only','control':control['checks'],'fault_checks':broken['checks']}
(H/'budget-fault-sensitivity.json').write_text(json.dumps(result,indent=2)+'\n')
shutil.rmtree(fault)
print(json.dumps(result))
