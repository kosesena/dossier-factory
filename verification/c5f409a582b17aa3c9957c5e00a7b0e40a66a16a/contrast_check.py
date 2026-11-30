"""Palette contrast calculation. Argument: exact candidate styles.css."""
from pathlib import Path
import re,json,sys
p=Path(sys.argv[1]).read_text();v=dict(re.findall(r'--([a-z-]+):\s*(#[0-9a-f]+)',p))
def lum(h):
 s=[int(h[i:i+2],16)/255 for i in (1,3,5)];s=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in s];return sum(x*y for x,y in zip(s,[.2126,.7152,.0722]))
rows=[]
for fg,bg in [('ink','page'),('muted','page'),('ink','card'),('muted','card'),('dark-muted','dark'),('lime','dark'),('known-ink','known-bg'),('contested-ink','contested-bg'),('info-ink','info-bg'),('error-ink','error-bg'),('info-ink','card')]:
 a,b=lum(v[fg]),lum(v[bg]);r=(max(a,b)+.05)/(min(a,b)+.05);rows.append(dict(check=fg+'/'+bg,ratio=r,ok=r>=4.5))
for c in re.findall(r'\.mono-\d+ \{ background: (#[0-9a-f]+)',p):
 r=1.05/(lum(c)+.05);rows.append(dict(check='white monogram/'+c,ratio=r,ok=r>=4.5))
print(json.dumps({'checks':rows},indent=2))
