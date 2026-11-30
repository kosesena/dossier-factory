"""Score already-captured controlled HTTP evidence; no new provider calls."""
from pathlib import Path
import json
from oracle import supported,collapse,prose
j=json.loads(Path('controlled-http-r3.json').read_text());rows=[]
for k,a in j['artifacts'].items():
    f=a['dossier']['fields']['ceo']
    served=[s for c in a['calls'] if c['status']==200 for s in c.get('served',[]) if s['text']=='Evidence Lab CEO: Dana Ruiz.']
    values=[supported('evidence-lab.test','ceo',s['text']) for s in served]
    citations=[c for c in f['citations'] if supported('evidence-lab.test','ceo',c['excerpt'])=='Dana Ruiz' and any(c['url']==s['url'] and collapse(c['excerpt']) in collapse(prose(s['text'])) for s in served)]
    rows.append({'scenario':k,'served_ceo_sentences':served,'independent_values':values,'returned_ceo':f['value'],'valid_returned_citations':citations,'extract_statuses':[c['status'] for c in a['calls'] if c['path'].endswith('/extract')],'elapsed_seconds':a['elapsed_seconds']})
Path('controlled-support-r3.json').write_text(json.dumps(rows,indent=2)+'\n')
