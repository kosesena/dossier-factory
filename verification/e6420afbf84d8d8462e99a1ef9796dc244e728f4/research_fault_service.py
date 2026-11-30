"""Disposable sensitivity fault only: restore obsolete extracted-prose confirmation."""
import sys
sys.path.insert(0,'/srv')
from app.research.build import Evidence
from app.__main__ import main
Evidence._header_only=lambda self,url,excerpt:url in self._pages and excerpt not in self._pages[url][1]
main()
