"""One disposable semantic fault: normalize unknown field instead of rejecting it.
Usage: python import_fault_setup.py /clean/candidate/stage-3
"""
from pathlib import Path
import shutil,sys
dst=Path(__file__).resolve().parent/'import-fault-app'
shutil.copytree(Path(sys.argv[1])/'app',dst)
p=dst/'imported_fields.py';s=p.read_text();old='name = candidate["field"]'
assert s.count(old)==1
s=s.replace(old,old+'\n        if name == "bogus":\n            name = candidate["field"] = "ceo"  # deliberate reviewer fault')
p.write_text(s)
