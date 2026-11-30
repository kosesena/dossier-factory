"""S12 malformed URLs through actual run_build, fake gateway/no network or cost claim."""
import asyncio,json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from app.research import build
from app.research.providers import Research,Claim
H=Path(__file__).parent;rows=[]
GOOD='https://valid.test/facts';DOMAIN='url-lab.test';EXCERPT='Url Lab CEO: Dana Ruiz.'
bad_urls=['https://[/p','https://]/p','https://[bad]/p','https://../p','https://./p','https://a]b/p','https://x[y]z/p','https:///p','https://[fe80::1%25en0]/p','https://[v1.a:b]/p']
def check(label,ok,actual=None):rows.append(dict(check=label,ok=bool(ok),actual=actual))
async def run(bad):
 rendered=[];originals=[]
 class Fake:
  failed=False
  def __init__(self,*a,**k):pass
  async def search(self,*a,**k):return [(bad,EXCERPT),(GOOD,EXCERPT)]
  async def research(self,*a):return Research((Claim('ceo','Dana Ruiz.',bad,EXCERPT),),(bad,GOOD))
  async def render(self,url,**k):
   rendered.append(url)
   return 'Kind: news\nRegistrant: valid.test\nCanonical: '+bad+'\n\n'+EXCERPT
  async def served_text(self,url):originals.append(url);return None
 build.Gateway=Fake
 try:
  result=await asyncio.wait_for(build.run_build(DOMAIN,on_spend=lambda n:None,cancelled=lambda:False),2)
  check('bad input does not abort '+bad,result.ok)
  check('good evidence retained '+bad,result.fields['ceo']['value']=='Dana Ruiz',result.fields['ceo']['value'])
  check('unusable own URL never read '+bad,rendered==[GOOD],rendered)
  check('unusable Canonical ignored '+bad,result.fields['ceo']['origins']==['valid.test'] and not originals,{'origins':result.fields['ceo']['origins'],'original_fetches':originals})
 except Exception as e:check('bad input does not abort '+bad,False,{'error':type(e).__name__,'message':str(e)})
async def main():
 for bad in bad_urls:await run(bad)
asyncio.run(main())
out=Path(sys.argv[2]) if len(sys.argv)>2 else H/'malformed-rules.json'
out.write_text(json.dumps({'candidate_sha':'6f3b582e0c670b840b55a1cff2bb2183f99bf5de','kind':'fake gateway; real engine reading/ranking; no HTTP or consumption claim','checks':rows},indent=2)+'\n')
print(json.dumps({'checks':len(rows),'failed':[r for r in rows if not r['ok']]}))
