"""C02 frozen boundary shapes, expanded into tiny independently scored corpora."""
import json,shutil
from pathlib import Path
from selection_oracle import corpus_expected
root=Path(__file__).parent;out=root/'combined-corpus';out.mkdir(exist_ok=True)
for folder in ('controlled-corpus','browser-only-corpus'):
    for p in (root/folder).glob('*.json'):shutil.copy2(p,out/p.name)
cases=[]
for length in (299,300,500,501):
    for ending in ('','\n','\r','\r\n','\u2028'):
        cases.append((f'length-{length}-{len(cases)}',length,ending,'plain'))
for shape in ('leading','trailing','middle','header','negated','duplicate'):
    cases.append((shape,0,'',shape))
for i,(label,length,ending,shape) in enumerate(cases):
    domain=f'boundary-{i}.test';base=f'{domain} CEO: Dana Ruiz'
    text=base+' '+('x'*(length-len(base)-2))+'.'+ending if length else base+'.'
    if shape=='leading':text='… '+text
    if shape=='trailing':text=base+' …'
    if shape=='middle':text=base+' … today.'
    if shape=='header':text='Company information.'
    if shape=='negated':text=f'{domain} CEO is not Dana Ruiz.'
    if shape=='duplicate':text=text+'\n'+text
    page=dict(url='https://'+domain+'/about',title=label,text=text,epochs=[0,1],searchable=True,kind='own',published_at=None,facts={},lineage={'registrant':domain,'canonical':None,'first_published_by':None})
    if shape=='header':page['facts']={'ceo':base+'.'}
    (out/(domain+'.json')).write_text(json.dumps(dict(domain=domain,names=[domain],pages=[page],research={'nimble':{'0':[],'1':[]}}),ensure_ascii=False))
expected=corpus_expected(out)
(root/'expected-combined.json').write_text(json.dumps(expected,indent=2,ensure_ascii=False))
print('controlled companies',len(expected['companies']))
print([(d,len(f['ceo']['candidates'])) for d,f in expected['companies'].items() if d.startswith('boundary')])
