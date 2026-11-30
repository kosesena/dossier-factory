"""Create the single disposable charge-after-answer fault, never modify the candidate.
Usage: python reservation_fault_setup.py /clean/candidate/stage-3
Then mount reservation-fault-app as /srv/app:ro in a separate disposable container.
"""
from pathlib import Path
import shutil,sys
h=Path(__file__).resolve().parent;dst=h/'reservation-fault-app'
shutil.copytree(Path(sys.argv[1])/'app',dst)
p=dst/'research/providers.py';text=p.read_text()
old='self._spend(cost)       # before the request leaves'
assert text.count(old)==1
text=text.replace(old,'pass                   # deliberate reviewer fault: charge only after answer')
old='answer = await self._watched(attempt(), timeout)'
assert text.count(old)==1
p.write_text(text.replace(old,old+'\n                        self._spend(cost)'))
