"""Corpus pages whose browser text adds support the served prose lacks, and whether the
skip rule (variant B) would classify them as showing nothing."""
import glob, importlib, json, sys, types
root = sys.argv[1] + "/app/research"
package = types.ModuleType("rs"); package.__path__ = [root]; sys.modules["rs"] = package
support = importlib.import_module("rs.support"); pages = importlib.import_module("rs.pages")
S = "/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample"
NAMES = (*support.FIELDS, *support.EXECUTIVE_TITLES, "investors")
def found(text, domain):
    return {(n, v) for e in pages.excerpts(text) for n in NAMES for v in support.supported_values(e, domain, n)}
total = differ = 0
for path in sorted(glob.glob(S + "/*.test.json")):
    c = json.load(open(path))
    for p in c["pages"]:
        total += 1
        static = p.get("static_text")
        if static is None or static == p["text"]: continue
        extra = found("\n" + p["text"], c["domain"]) - found("\n" + static, c["domain"])
        if not extra: continue
        differ += 1
        hint = len(static) >= 300 or not static or any(w in static.lower() for w in ("javascript", "loading"))
        print(p["url"], "searchable" if p.get("searchable", True) else "hidden", "len", len(static), "hinted" if hint else "NO HINT", repr(static[:90]), sorted(map(str, extra))[:3])
print(f"{differ} of {total} pages show support only in a browser")
