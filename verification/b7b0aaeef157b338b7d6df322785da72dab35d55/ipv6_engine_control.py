"""F5 spelling control: exact engine output, not an import-validator assumption."""
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from app.research.lineage import url_host
urls=['https://[2001:DB8::1]/x','https://[2001:db8::1]/x']
result={url:url_host(url) for url in urls}
Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
assert set(result.values())=={'2001:db8::1'},result
print(json.dumps(result))
