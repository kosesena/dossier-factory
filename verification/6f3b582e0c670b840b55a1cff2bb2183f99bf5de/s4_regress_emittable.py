"""S4-F5 / D4-13: every origin the engine can emit passes the exact test (url_host gives it
back from build(x)) and has an origin's form; other spellings fail the test. Engine only.
Usage: s4_regress_emittable.py <stage-4 dir>"""
import importlib, random, sys, types
root = sys.argv[1] + "/app/research"
package = types.ModuleType("rs"); package.__path__ = [root]; sys.modules["rs"] = package
lineage = importlib.import_module("rs.lineage")

def exact(x):                       # D4-13 (1), written out so that it also runs on a revision without is_emittable
    return bool(x) and lineage.url_host(f"https://[{x}]/" if ":" in x else f"https://www.{x}/") == x
emittable = getattr(lineage, "is_emittable", exact)

def form(x):
    return x == x.lower() and not x.endswith(".") and not any(c.isspace() or c in "/?#@[]" for c in x) and not (":" in x and "%" in x)

failures = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name, detail)
    if not ok: failures.append(name)

random.seed(5)
ATOMS = ["a", "B", "0", ".", ".", "-", "_", "%", "%2F", "%2f", "www.", "WWW.", "www", "\\", "|", "<", "'", '"', "{", "^", "é", "É", "İ", "ß",
         "ẞ", "Σ", "ς", "。", "．", "ﬀ", "K", "Å", "ǅ", ":", "[", "]", "@", "?", "#", "/", "::1", "xn--", "*", "!", ";", "=", "~",
         "​", "　", " ", "\t", " ", "fe80::A", "2001:DB8::1", "%25", "EN0"]
hosts = []
for _ in range(150000):
    host = "".join(random.choice(ATOMS) for _ in range(random.randint(1, 7)))
    if random.random() < 0.25: host = f"[{host}]"
    elif random.random() < 0.1: host = f"[{random.choice(['fe80::A', '2001:DB8::1', '::1'])}%{host}]"
    hosts.append(host)
from_urls = {x for h in hosts if (x := lineage.url_host(f"https://{h}/p"))}
labels = ["a", "WWW", "www", "x-1", "test", "ACME", "0"]
headers = [".".join(random.choice(labels) for _ in range(random.randint(2, 6))) + random.choice(["", "."]) for _ in range(20000)]
from_headers = {x for h in headers if (x := lineage._domain(h))}
for name, outputs in (("url_host(any URL)", from_urls), ("_domain(any header)", from_headers)):
    refused = sorted(x for x in outputs if not emittable(x)); odd = sorted(x for x in outputs if not form(x))
    check(f"{name}: every output passes the exact test", not refused, f"{len(outputs)} outputs, {len(refused)} fail {refused[:4]}")
    check(f"{name}: every output has an origin's form", not odd, f"{len(odd)} do not {odd[:4]}")
for x in ("www.o.test", "2001:db8::1", "a\\b.test", "localhost", "a_b.test", "127.0.0.1", "::ffff:1.2.3.4"):
    check(f"accepted: {x!r}", emittable(x))
for x in ("2001:DB8::1", "O.test", "o.test.", "o..", "a/b", "u@h", "a b", "a\tb", "a?b", "a#b", "[::1]", "x:y", "v1.a:b",
          "fe80::1%en0", "fe80::1%EN0", "::1%", "o.test:80", "", ".", ".."):
    check(f"refused: {x!r}", not emittable(x))
for host in ("[fe80::1%EN0]", "[fe80::1%en0]", "[::1%.]"):
    check(f"a zoned host is no usable host: {host}", lineage.url_host(f"https://{host}/") == "")
check("is_emittable is the engine's own function, equal to the exact test", getattr(lineage, "is_emittable", None) is not None
      and all(lineage.is_emittable(t) == exact(t) for t in ["".join(random.choice(ATOMS) for _ in range(random.randint(0, 5))) for _ in range(50000)]))
sys.exit(bool(failures))
