"""Diagnostic after final500-newline scenario: prove WebRouter preserves boundary."""
import asyncio,json
from pathlib import Path
from web_router import AsyncWebRouter
async def main():
    r=await AsyncWebRouter('nimble',provider_config={'nimble':{'max_retries':0}}).search('evidence-lab.test chief executive',search_depth='lite',max_results=10,data_apis=False)
    x=r.results[0]
    d={'url':x.url,'content_length':len(x.content),'ends_with_linebreak':x.content.endswith('\n'),'content':x.content}
    Path('sdk-text-r4.json').write_text(json.dumps(d,indent=2)+'\n')
asyncio.run(main())
