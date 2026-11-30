"""Show the CR boundary reaches WebRouter intact, no app source edits."""
import asyncio,json,urllib.request
from pathlib import Path
from web_router import AsyncWebRouter
async def main():
    prefix='Evidence Lab CEO: Dana Ruiz '
    sentence=prefix+'a'*(299-len(prefix)-1)+'.'
    config={'refusals':0,'delay':.05,'extract_refuse':True,'snippet':sentence+'\r'}
    req=urllib.request.Request('http://s1-verify-controlled-r5:8080/configure',json.dumps(config).encode(),headers={'Content-Type':'application/json'})
    urllib.request.urlopen(req,timeout=5).read()
    response=await AsyncWebRouter('nimble',provider_config={'nimble':{'max_retries':0}}).search('evidence-lab.test chief executive',search_depth='lite',max_results=10,data_apis=False)
    result=response.results[0]
    Path('sdk-linebreak-r5.json').write_text(json.dumps({'url':result.url,'length':len(result.content),'ends_cr':result.content.endswith('\r'),'content':result.content},indent=2)+'\n')
asyncio.run(main())
