"""Self-check the verifier's independent S2 oracle, before any candidate execution."""
from itertools import permutations
import json
from selection_oracle import *

checks = []
def check(name, condition):
    checks.append({'name': name, 'ok': bool(condition)})
    assert condition, name

def c(value='Dana Ruiz', **kw):
    return {'value': value, 'url': 'https://evidence-lab.test/team',
            'excerpt': 'Evidence Lab CEO: '+str(value)+'.', 'provider': 'nimble',
            'kind': 'own', 'published_at': None, 'retrieved_at': '2026-03-01T09:00:00Z', **kw}

def winner(left, right):
    return select([left, right])['candidates'][0]

check('empty unknown', select([]) == {'value': None, 'status': 'unknown', 'citations': [], 'candidates': []})
check('single known', select([c()])['status'] == 'known')
check('different contested', select([c(), c('Sam Ortiz')])['status'] == 'contested')
check('trimmed same value', select([c(), c(' Dana Ruiz ')])['status'] == 'known')
for high, low in [('own','news'), ('filing','news'), ('news','aggregator'), ('news',None)]:
    check('authority '+str((high,low)), winner(c(kind=low,published_at='2026-01-01T00:00:00Z'),c('Sam Ortiz',kind=high))['value']=='Sam Ortiz')
check('own filing equal', winner(c(kind='own',url='https://z.test'),c('Sam Ortiz',kind='filing',url='https://a.test'))['value']=='Sam Ortiz')
check('null aggregator equal', winner(c(kind=None,url='https://a.test'),c('Sam Ortiz',kind='aggregator',url='https://z.test'))['value']=='Dana Ruiz')
check('valid above missing', winner(c(url='https://a.test'),c('Sam Ortiz',url='https://z.test',published_at='1800-01-01T00:00:00Z'))['value']=='Sam Ortiz')
check('later actual instant', winner(c(published_at='2026-01-02T01:00:00+02:00'),c('Sam Ortiz',published_at='2026-01-02T00:00:00Z'))['value']=='Sam Ortiz')
check('same instant URL', winner(c(url='https://a.test',published_at='2026-01-02T01:00:00+01:00'),c('Sam Ortiz',url='https://z.test',published_at='2026-01-02T00:00:00Z'))['value']=='Dana Ruiz')
check('unicode URL', winner(c(url='https://a.test/é'),c('Sam Ortiz',url='https://a.test/z'))['value']=='Sam Ortiz')
for earlier,later in zip(PROVIDERS,list(PROVIDERS)[1:]):
    check('provider '+earlier, winner(c(provider=later),c('Sam Ortiz',provider=earlier))['value']=='Sam Ortiz')
check('numeric not lexical', winner(c(20),c(3))['value']==3)
check('string codepoint', winner(c('Zürich'),c('Århus'))['value']=='Zürich')
items=[c('Sam Ortiz',kind='news'), c(url='https://a.test/team'), c(kind='filing',url='https://z.test/team')]
result=select(items)
check('all selected value citations in rank order',[x['url'] for x in result['citations']]==['https://a.test/team','https://z.test/team'])
check('exactly one selected',sum(x['selected'] for x in result['candidates'])==1)
for i, order in enumerate(permutations(items)):
    check('permutation deterministic '+str(i),select(order)==result)

domain='evidence-lab.test';url='https://WWW.Evidence-Lab.TEST./team'
for text,expected in [('Kind: invalid\n\nprose','own'),('Kind: news\n\nprose','news'),('prose','own')]:
    check('kind '+text,metadata(domain,url,text)[0]==expected)
check('external fallback',metadata(domain,'https://external.test','prose')[0]=='aggregator')
for invalid in ['2026-01-01','2026-01-01T00:00:00','2026-02-30T00:00:00Z','garbage']:
    check('invalid publication '+invalid,metadata(domain,url,'Published: '+invalid+'\n\nprose')[1] is None)
check('valid publication',metadata(domain,url,'Published: 2026-01-01T00:00:00+03:00\n\nprose')[1]=='2026-01-01T00:00:00+03:00')

text='Evidence Lab CEO: Dana Ruiz.'
def long(n):
    prefix='Evidence Lab CEO: Dana Ruiz '
    return prefix+'a'*(n-len(prefix)-1)+'.'
for name,br in [('lf','\n'),('cr','\r'),('crlf','\r\n'),('ls','\u2028')]:
    for label,value in [('299',long(299)+br),('exact300',long(300-len(br))+br),('ellipsis',text[:-1]+'...'+br),('leading','... '+text+br)]:
        check('linebreak '+name+label, bool(page_candidates(domain,url,value)['ceo']))
for label,value,expected in [('short tail',text[:-1],True),('mid dots',text[:-1]+' ... in office.',True),('mid unicode',text[:-1]+' … in office.',True),('edge dots','... '+text,True),('edge unicode','… '+text,True),('edge end',text[:-1]+'...',True),('whole300',long(300),True),('whole301',long(301),True),('whole500',long(500),True),('over501',long(501),False),('trailing spaces',long(299)+' ',True),('ellipsis own line','...\n'+text,True),('later after cut','... fragment. '+text,True),('trailing standalone','Intro. '+text+' …',True)]:
    check(label,bool(page_candidates(domain,url,value)['ceo'])==expected)
multi=page_candidates(domain,url,'Kind: news\n\n'+text+'\nEvidence Lab CEO: Sam Ortiz.\n'+text)
check('multiple values per page',len(multi['ceo'])==2)
check('first supporting sentence',multi['ceo'][0]['excerpt']==text)
check('metadata from header',all(x['kind']=='news' for x in multi['ceo']))
check('header never cited',not page_candidates(domain,url,'Facts: '+text+'\n\nNo details.')['ceo'])
check('negation no candidate',not page_candidates(domain,url,'Evidence Lab reportedly has CEO Dana Ruiz.')['ceo'])
print(json.dumps({'checks':checks,'passed':len(checks)},ensure_ascii=False,indent=2))
