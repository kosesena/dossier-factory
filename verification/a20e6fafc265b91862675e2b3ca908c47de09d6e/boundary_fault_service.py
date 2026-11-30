"""Disposable in-memory fault: restore the obsolete LF-only edge predicate."""
import sys
sys.path.insert(0,'/srv')
from app.research import pages
from app.__main__ import main
pages._ends_with_line_break=lambda text: '\n' in text[len(text.rstrip()):]
main()
