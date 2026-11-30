import sys
sys.path.insert(0, "/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web")
from mockweb.__main__ import build_server
corpus = "/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample"
build_server(int(sys.argv[1]), corpus, "local-admin").serve_forever()
