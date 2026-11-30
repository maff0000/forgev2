"""Source-authored usefulness benchmark for a pinned Graphify. Run only in a disposable, network-denied container.

Ground truth is written here by hand next to the source it describes; Graphify output is never used to build it.
"""
import itertools, json, os, pathlib, shutil, subprocess, time

OUT = pathlib.Path(os.environ.get("BENCH_OUT", "/out"))
BASE = pathlib.Path("/tmp/bench")
ENV = dict(os.environ)
R = {}


def write(root, files):
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def build(root, out, extra_env=None, timeout=300):
    """git-init the copy, build from empty with the engine form, return (graph or None, seconds, rc)."""
    for a in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "c"]):
        subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True, env=ENV)
    shutil.rmtree(out, ignore_errors=True)
    t = time.time()
    p = subprocess.run(["graphify", "update", str(root), "--force"], capture_output=True, text=True,
                       env={**ENV, "GRAPHIFY_OUT": str(out), **(extra_env or {})}, timeout=timeout)
    g = pathlib.Path(out) / "graph.json"
    return (json.loads(g.read_text()) if g.exists() else None), round(time.time() - t, 2), p.returncode, p.stdout[-1500:] + p.stderr[-1500:]


def sym(label):
    return str(label).strip().lstrip(".").split("(")[0]


def edges(g):
    node = {n["id"]: n for n in g["nodes"]}
    out = []
    for l in g.get("links", g.get("edges", [])):
        a, b = node.get(l["source"]), node.get(l["target"])
        if not a or not b:
            continue
        fa, fb = a.get("source_file") or "", b.get("source_file") or ""
        entry = lambda n, f: sym(n.get("label")) in (os.path.basename(f), os.path.basename(f) + " script")
        sa = None if entry(a, fa) else sym(a.get("label"))
        sb = None if entry(b, fb) else sym(b.get("label"))
        out.append((l.get("relation"), (fa, sa), (fb, sb), l.get("confidence")))
    return out


# ---------------------------------------------------------------- part 1: isolate the missed-call cause
STYLES = {
    "plain": ("import {m}", "{m}.target_fn()"),
    "alias": ("import {m} as H", "H.target_fn()"),
    "from": ("from {m} import target_fn", "target_fn()"),
    "from-alias": ("from {m} import target_fn as t2", "t2()"),
}
cases = []
for ext, style, layout, where in itertools.product((".py", ""), STYLES, ("same-dir", "path-insert", "package"), ("function", "module")):
    cid = f"{'py' if ext else 'noext'}-{style}-{layout}-{where}"
    root = BASE / "f" / cid
    imp, call = STYLES[style]
    head = "#!/usr/bin/env python3\n"
    if layout == "same-dir":
        lib, caller, mod = "helperlib.py", f"caller{ext}", "helperlib"
    elif layout == "path-insert":
        lib, caller, mod = "lib/helperlib.py", f"bin/caller{ext}", "helperlib"
        head += 'import os, sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))\n'
    else:
        lib, caller, mod = "pkg/helperlib.py", f"caller{ext}", "pkg.helperlib"
        if style == "plain":
            call = "pkg.helperlib.target_fn()"
    body = head + imp.format(m=mod) + "\n\n"
    c = call.format(m=mod)
    body += f"def run():\n    {c}\n\nrun()\n" if where == "function" else f"{c}\n"
    files = {lib: "def target_fn():\n    return 1\n", caller: body}
    if layout == "package":
        files["pkg/__init__.py"] = ""
    write(root, files)
    if not ext:
        os.chmod(root / caller, 0o755)
    g, secs, rc, _ = build(root, f"/tmp/intel/f/{cid}")
    es = edges(g) if g else []
    caller_present = bool(g) and any((n.get("source_file") == caller) for n in g["nodes"])
    want_from = (caller, "run" if where == "function" else None)
    exact = any(r == "calls" and a == want_from and b == (lib, "target_fn") for r, a, b, _ in es)
    any_call = any(r == "calls" and a[0] == caller and b == (lib, "target_fn") for r, a, b, _ in es)
    imp_edge = any(str(r).startswith("import") and a[0] == caller and b[0] == lib for r, a, b, _ in es)
    cases.append({"case": cid, "rc": rc, "caller_in_graph": caller_present, "import_edge": imp_edge, "call_edge_exact_source": exact, "call_edge_any_source_in_caller": any_call})
R["factorial"] = cases

extra = []
for cid, imp, call in (("import-pkg-as-same-name", "import pkg.helperlib as helperlib", "helperlib.target_fn()"),
                       ("import-pkg-as-other-name", "import pkg.helperlib as H", "H.target_fn()"),
                       ("from-pkg-import-module", "from pkg import helperlib", "helperlib.target_fn()"),
                       ("from-pkg-import-module-as", "from pkg import helperlib as H", "H.target_fn()")):
    for ext in (".py", ""):
        root = BASE / "x" / f"{cid}{ext}"
        caller = f"caller{ext}"
        write(root, {"pkg/__init__.py": "", "pkg/helperlib.py": "def target_fn():\n    return 1\n", caller: f"#!/usr/bin/env python3\n{imp}\n\ndef run():\n    {call}\n\nrun()\n"})
        g, secs, rc, _ = build(root, f"/tmp/intel/x/{cid}{ext or '-noext'}")
        extra.append({"case": cid + (".py" if ext else " (no extension)"), "call_edge": any(r == "calls" and a == (caller, "run") and b == ("pkg/helperlib.py", "target_fn") for r, a, b, _ in edges(g))})
R["factorial_extra"] = extra

# determinism: same content, same path rebuilt; then another path; commit time held fixed
det = {}
fixed = {"GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"}
ENV.update(fixed)
seed = BASE / "detseed"
shutil.rmtree(seed, ignore_errors=True)
write(seed, {f"m{i}.py": f"import m{(i+1)%12}\nfrom m{(i+3)%12} import f{(i+3)%12}\n\ndef f{i}():\n    f{(i+3)%12}()\n" for i in range(12)})
runs = {}
for label, place in (("path A first", "detA"), ("path A again", "detA"), ("path B", "other/detB")):
    c = BASE / place / "repo"
    shutil.rmtree(c, ignore_errors=True)
    shutil.copytree(seed, c)
    g, *_ = build(c, f"/tmp/intel/det/{label.replace(' ', '')}")
    runs[label] = (g, subprocess.run(["git", "-C", str(c), "rev-parse", "HEAD"], capture_output=True, text=True, env=ENV).stdout.strip())
def diff(a, b):
    keys = sorted(set(a) | set(b))
    out = {k: "differs" for k in keys if a.get(k) != b.get(k)}
    for k in ("nodes", "links"):
        if k in out:
            x = sorted(json.dumps(i, sort_keys=True) for i in a.get(k, [])); y = sorted(json.dumps(i, sort_keys=True) for i in b.get(k, []))
            if x == y:
                out[k] = "same set, different order"
            else:
                out[k] = {"only_first": sorted(set(x) - set(y))[:3], "only_second": sorted(set(y) - set(x))[:3]}
    return out
det["same_path"] = diff(runs["path A first"][0], runs["path A again"][0])
det["other_path"] = diff(runs["path A first"][0], runs["path B"][0])
det["commits_equal"] = len({v[1] for v in runs.values()}) == 1
det["top_level_keys"] = sorted(runs["path B"][0])
ENV.update({"GIT_AUTHOR_DATE": "2026-02-02T00:00:00Z", "GIT_COMMITTER_DATE": "2026-02-02T00:00:00Z"})
c = BASE / "detC" / "repo"
shutil.copytree(seed, c)
g, *_ = build(c, "/tmp/intel/det/otherdate")
det["same_content_other_commit_date"] = diff(runs["path A first"][0], g)
R["determinism"] = det
for k in fixed:
    ENV.pop(k)

# ---------------------------------------------------------------- part 2: representative multi-language corpus
F = {
    "py/app.py": "from services.users import create_user\nfrom services import billing\nfrom services.orders import process as process_order\nimport services.reports as reports\n\n\ndef main():\n    u = create_user('a')\n    billing.charge(u)\n    process_order(u)\n    reports.render(u)\n    u.save()\n    # delete_everything() is only mentioned in this comment\n    getattr(billing, 'refund')(u)\n\n\nif __name__ == '__main__':\n    main()\n",
    "py/services/__init__.py": "",
    "py/services/users.py": "from models import User\n\n\ndef create_user(name):\n    return User(name)\n",
    "py/services/billing.py": "def charge(user):\n    return _audit(user)\n\n\ndef refund(user):\n    return None\n\n\ndef _audit(user):\n    return user\n",
    "py/services/orders.py": "def process(item):\n    return item\n",
    "py/services/invoices.py": "def process(item):\n    return item\n\n\ndef delete_everything():\n    return None\n",
    "py/services/reports.py": "def render(user):\n    return str(user)\n",
    "py/models.py": "class Base:\n    def save(self):\n        return True\n\n\nclass User(Base):\n    def __init__(self, name):\n        self.name = name\n",
    "js/package.json": '{"name": "demo", "type": "module"}\n',
    "js/index.js": "import { add, mul as times } from './util.js';\nimport * as fmt from './format.js';\n\nexport function total(a, b) {\n  return fmt.money(times(add(a, b), 2));\n}\n",
    "js/util.js": "export function add(a, b) { return a + b; }\nexport const mul = (a, b) => a * b;\n",
    "js/format.js": "export function money(v) { return `$${v}`; }\n",
    "js/legacy.cjs": "const helper = require('./helper.cjs');\nfunction start() { return helper.ping(); }\nmodule.exports = { start };\n",
    "js/helper.cjs": "function ping() { return 'pong'; }\nmodule.exports = { ping };\n",
    "ts/tsconfig.json": '{"compilerOptions": {"baseUrl": ".", "paths": {"@lib/*": ["lib/*"]}}}\n',
    "ts/main.ts": "import { Repo } from '@lib/repo';\nimport { log } from './lib/log';\n\nexport function boot(): void {\n  const r = new Repo();\n  r.load();\n  log('up');\n}\n",
    "ts/lib/repo.ts": "import { log } from './log';\nexport interface Loader { load(): void; }\nexport class BaseRepo { close(): void {} }\nexport class Repo extends BaseRepo implements Loader {\n  load(): void { log('load'); }\n}\n",
    "ts/lib/log.ts": "export function log(m: string): void { console.log(m); }\n",
    "sh/run.sh": "#!/usr/bin/env bash\nset -eu\n. \"$(dirname \"$0\")/lib.sh\"\n\nmain() {\n  say_hello world\n  \"$(dirname \"$0\")/other.sh\"\n}\nmain \"$@\"\n",
    "sh/lib.sh": "say_hello() {\n  printf 'hello %s\\n' \"$1\"\n}\n",
    "sh/other.sh": "#!/usr/bin/env bash\necho other\n",
    "go/go.mod": "module example.invalid/demo\n\ngo 1.22\n",
    "go/main.go": "package main\n\nimport \"example.invalid/demo/store\"\n\nfunc main() {\n\ts := store.New()\n\ts.Put(\"k\")\n}\n",
    "go/store/store.go": "package store\n\ntype Store struct{}\n\nfunc New() *Store { return &Store{} }\n\nfunc (s *Store) Put(k string) {}\n",
    "docs/README.md": "# Demo\n\n## Billing\n\nCharges are made by `charge` in [billing](../py/services/billing.py).\n",
}
def e(a, sa, b, sb):
    return ((a, sa), (b, sb))
CALLS = [
    e("py/app.py", "main", "py/services/users.py", "create_user"), e("py/app.py", "main", "py/services/billing.py", "charge"),
    e("py/app.py", "main", "py/services/orders.py", "process"), e("py/app.py", "main", "py/services/reports.py", "render"),
    e("py/app.py", "main", "py/models.py", "save"), e("py/app.py", None, "py/app.py", "main"),
    e("py/services/users.py", "create_user", "py/models.py", "User"), e("py/services/billing.py", "charge", "py/services/billing.py", "_audit"),
    e("js/index.js", "total", "js/util.js", "add"), e("js/index.js", "total", "js/util.js", "mul"), e("js/index.js", "total", "js/format.js", "money"),
    e("js/legacy.cjs", "start", "js/helper.cjs", "ping"),
    e("ts/main.ts", "boot", "ts/lib/repo.ts", "load"), e("ts/main.ts", "boot", "ts/lib/log.ts", "log"), e("ts/main.ts", "boot", "ts/lib/repo.ts", "Repo"),
    e("ts/lib/repo.ts", "load", "ts/lib/log.ts", "log"),
    e("sh/run.sh", "main", "sh/lib.sh", "say_hello"), e("sh/run.sh", None, "sh/run.sh", "main"), e("sh/run.sh", "main", "sh/other.sh", None),
    e("go/main.go", "main", "go/store/store.go", "New"), e("go/main.go", "main", "go/store/store.go", "Put"),
]
IMPORTS = [("py/app.py", "py/services/__init__.py"), ("py/app.py", "py/services/users.py"), ("py/app.py", "py/services/billing.py"), ("py/app.py", "py/services/orders.py"), ("py/app.py", "py/services/reports.py"),
           ("py/services/users.py", "py/models.py"), ("js/index.js", "js/util.js"), ("js/index.js", "js/format.js"), ("js/legacy.cjs", "js/helper.cjs"),
           ("ts/main.ts", "ts/lib/repo.ts"), ("ts/main.ts", "ts/lib/log.ts"), ("ts/lib/repo.ts", "ts/lib/log.ts"), ("sh/run.sh", "sh/lib.sh"), ("go/main.go", "go/store/store.go")]
INHERITS = [e("py/models.py", "User", "py/models.py", "Base"), e("ts/lib/repo.ts", "Repo", "ts/lib/repo.ts", "BaseRepo"), e("ts/lib/repo.ts", "Repo", "ts/lib/repo.ts", "Loader")]
SYMBOLS = {"py/app.py": ["main"], "py/services/users.py": ["create_user"], "py/services/billing.py": ["charge", "refund", "_audit"], "py/services/orders.py": ["process"],
           "py/services/invoices.py": ["process", "delete_everything"], "py/services/reports.py": ["render"], "py/models.py": ["Base", "save", "User"],
           "js/index.js": ["total"], "js/util.js": ["add", "mul"], "js/format.js": ["money"], "js/legacy.cjs": ["start"], "js/helper.cjs": ["ping"],
           "ts/main.ts": ["boot"], "ts/lib/repo.ts": ["Loader", "BaseRepo", "close", "Repo", "load"], "ts/lib/log.ts": ["log"],
           "sh/run.sh": ["main"], "sh/lib.sh": ["say_hello"], "go/main.go": ["main"], "go/store/store.go": ["Store", "New", "Put"], "docs/README.md": ["Demo", "Billing"]}
TRAPS = {"comment mention became a call": e("py/app.py", "main", "py/services/invoices.py", "delete_everything"),
         "call bound to the wrong same-named function": e("py/app.py", "main", "py/services/invoices.py", "process"),
         "dynamic getattr call asserted": e("py/app.py", "main", "py/services/billing.py", "refund")}
root = BASE / "corpus"
write(root, F)
for s in ("sh/run.sh", "sh/other.sh"):
    os.chmod(root / s, 0o755)
digests, secs_list = [], []
for i in range(3):
    c = BASE / f"corpus{i}"
    shutil.copytree(root, c)
    g, secs, rc, log = build(c, f"/tmp/intel/corpus{i}")
    secs_list.append(secs)
    digests.append(subprocess.run(["sha256sum", f"/tmp/intel/corpus{i}/graph.json"], capture_output=True, text=True).stdout.split()[0])
es = edges(g)
nodes = {}
for n in g["nodes"]:
    nodes.setdefault(n.get("source_file") or "", set()).add(sym(n.get("label")))
calls = {(a, b) for r, a, b, _ in es if r == "calls"}
imports = {(a[0], b[0]) for r, a, b, _ in es if str(r).startswith("import")}
inh = {(a, b) for r, a, b, _ in es if r in ("inherits", "extends", "implements")}
lang = lambda p: p.split("/")[0]
def score(want, got):
    by = {}
    for w in want:
        l = lang(w[0][0] if isinstance(w[0], tuple) else w[0])
        d = by.setdefault(l, [0, 0])
        d[1] += 1
        d[0] += w in got
    return {"found": sum(w in got for w in want), "expected": len(want), "by_language": {k: f"{v[0]}/{v[1]}" for k, v in by.items()},
            "missed": [str(w) for w in want if w not in got], "unexpected": [str(x) for x in sorted(got - set(want), key=str)]}
sym_found = [(f, s) for f, ss in SYMBOLS.items() for s in ss if s in nodes.get(f, set())]
R["corpus"] = {
    "builds_s": secs_list, "identical_graph_digests": len(set(digests)) == 1, "nodes": len(g["nodes"]), "edges": len(es),
    "file_coverage": {"expected": len(SYMBOLS), "represented": sum(f in nodes for f in SYMBOLS), "missing": [f for f in SYMBOLS if f not in nodes]},
    "symbol_coverage": {"expected": sum(map(len, SYMBOLS.values())), "found": len(sym_found), "missing": [f"{f}:{s}" for f, ss in SYMBOLS.items() for s in ss if (f, s) not in sym_found]},
    "calls": score(CALLS, calls), "imports": score(IMPORTS, imports), "inherits": score(INHERITS, inh),
    "traps": {k: (v in calls) for k, v in TRAPS.items()},
    "confidence_of_call_edges": {str(c): sum(1 for r, _, _, k in es if r == "calls" and k == c) for c in {k for r, _, _, k in es if r == "calls"}},
}

(OUT / "bench.json").write_text(json.dumps(R, indent=1))
print("done")
