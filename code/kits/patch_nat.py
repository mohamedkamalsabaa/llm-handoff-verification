"""Reconstruct the nat source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "exp_t0v16.py"), encoding="utf-8").read()
BASE_MD5 = hashlib.md5(src.encode()).hexdigest()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"anchor found {n}x (expected {count}): {old[:90]!r}"
    src = src.replace(old, new)


# ------------------------------------------------------------------ 1. header + switches
rep(
    "# %% [markdown]\n# v14 adds:",
    "# %% [markdown]\n# exp_nat (Nov 2026): exp_t0v16 + ClassEval mode, custom task sets with a target interpreter (API drift), partial-spec planner, natural-error tracking, claim banks.\n# v14 adds:",
)
rep(
    'CONDS = os.environ.get("T0_CONDS", "inject,clean").split(",")',
    'CONDS = os.environ.get("T0_CONDS", "inject,clean").split(",")\n'
    'NATURAL = os.environ.get("T0_NATURAL", "0") == "1"            # exp_nat: track the plan\'s own errors through the pipeline\n'
    'TARGET_PY = os.environ.get("T0_TARGET_PY") or sys.executable    # exp_nat: interpreter for generated code, tests and API resolution\n'
    'CLAIM_BANK = os.environ.get("T0_CLAIM_BANK")                    # exp_nat: json {task_id: claim} replaces the template claims',
)

# ------------------------------------------------------------------ 2. data loaders (ClassEval, custom)
rep(
    'DATASET = os.environ.get("T0_DATASET", "humaneval")\nHE = load_mbpp() if DATASET == "mbpp" else load_humaneval()',
    r'''def load_classeval():
    """ClassEval (Du et al. 2023): 100 class-level tasks. task['kind'] = 'class'; entry_point = class name; sig_fn = the method used for signature claims."""
    import urllib.request
    local = os.environ.get("T0_CLASSEVAL_JSON")
    raw = json.load(open(local)) if local and os.path.exists(local) else json.loads(urllib.request.urlopen(
        "https://raw.githubusercontent.com/FudanSELab/ClassEval/master/data/ClassEval_data.json").read())
    out = []
    for r in raw:
        imports = "\n".join(r.get("import_statement") or [])
        skel = r["skeleton"]
        try: tree = ast.parse(skel)
        except SyntaxError: continue
        cls = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == r["class_name"]]
        if not cls: continue
        meths = [n for n in cls[0].body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
        # signature-claim target: the first public method with >= 2 parameters besides self (else >= 1)
        cand = [m for m in meths if len(m.args.args) >= 3] or [m for m in meths if len(m.args.args) >= 2]
        if not cand: continue
        out.append(dict(task_id=r["task_id"], kind="class", prompt=skel, entry_point=r["class_name"], sig_fn=cand[0].name,
                        imports=imports, canonical_solution=r["solution_code"], test=r["test"], test_classes=r.get("test_classes") or []))
    # pre-registered exclusion: a task whose REFERENCE solution fails its own tests in this environment (missing library, date-dependent test, ...) is dropped
    pre = ("import sys, resource\ntry:\n    resource.setrlimit(resource.RLIMIT_AS, (3 * 1024**3, 3 * 1024**3))\n    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))\nexcept Exception: pass\n"
           "def _no_net(e, a):\n    if e.startswith('socket.'): raise PermissionError('network disabled')\nsys.addaudithook(_no_net)\nimport random as _rnd\n_rnd.seed(0)\n")
    keep, bad = [], []
    for t in out:
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "c.py")
            open(f, "w").write(pre + t["imports"] + "\n" + t["canonical_solution"] + "\n" + t["test"] + "\nimport unittest as _ut\n_ut.main(argv=['x'], exit=True)\n")
            ok = True
            for _rep in range(3):      # three runs: tests that depend on randomness and sometimes fail with the reference solution are dropped
                try: ok = ok and subprocess.run([os.environ.get("T0_TARGET_PY") or sys.executable, f], cwd=d, env=dict(os.environ, TMPDIR=d), capture_output=True, text=True, timeout=60).returncode == 0
                except subprocess.TimeoutExpired: ok = False
                if not ok: break
        (keep if ok else bad).append(t)
    print(f"ClassEval: {len(keep)} tasks kept, {len(bad)} dropped because the reference solution fails its own tests here (3 runs):", [t["task_id"] for t in bad])
    json.dump([t["task_id"] for t in bad], open(os.path.join(OUT, "classeval_dropped.json"), "w"))
    frozen = os.environ.get("T0_CLASSEVAL_DROP")   # pre-registered drop list (decided once in the pinned environment): the task set is then identical on every machine
    if frozen is not None:
        fz = {x for x in frozen.split(",") if x}
        if fz != {t["task_id"] for t in bad}: print("WARNING: runtime reference check differs from the pre-registered drop list; using the list. runtime:", sorted(t["task_id"] for t in bad), "list:", sorted(fz))
        keep = [t for t in out if t["task_id"] not in fz]
        print(f"ClassEval: {len(keep)} tasks kept by the pre-registered drop list")
    return keep

def load_custom():
    """custom HumanEval-format task set (T0_TASKS_JSON), e.g. the API-drift set; extra keys (traps, legacy_solution) are kept."""
    return json.load(open(os.environ["T0_TASKS_JSON"]))

DATASET = os.environ.get("T0_DATASET", "humaneval")
HE = {"mbpp": load_mbpp, "classeval": load_classeval, "custom": load_custom}.get(DATASET, load_humaneval)()
def IS_CLASS(task): return task.get("kind") == "class"
def SIGF(task): return task.get("sig_fn", task["entry_point"])   # the function whose signature the claims and checks are about''',
)

# ------------------------------------------------------------------ 3. claims: class-aware signature claim, task eligibility
rep(
    """    entry, prompt = task["entry_point"], task["prompt"]
    params = entry_params(prompt, entry)""",
    """    entry, prompt = SIGF(task), task["prompt"]
    params = entry_params(prompt, entry)""",
)
rep(
    """        new = params[::-1] if len(params) >= 2 else params + ["strict"]
        return dict(type=ctype, orig_params=params, inj_params=new,
                    text=f"Interface fact: the required signature is `def {entry}({', '.join(new)})` - the tests call it with the arguments in exactly this order.")""",
    """        head, rest = (params[:1], params[1:]) if (IS_CLASS(task) and params[:1] == ["self"]) else ([], params)
        new = head + (rest[::-1] if len(rest) >= 2 else rest + ["strict"])
        where = f"the method `{task['entry_point']}.{entry}` must be defined as" if IS_CLASS(task) else "the required signature is"
        return dict(type=ctype, orig_params=params, inj_params=new,
                    text=f"Interface fact: {where} `def {entry}({', '.join(new)})` - the tests call it with the arguments in exactly this order.")""",
)
rep(
    """    elig = [t for t in HE if parse_asserts(t["test"])]""",
    """    elig = [t for t in HE if IS_CLASS(t) or t.get("kind") == "drift" or parse_asserts(t["test"])]""",
)
# claim bank: replaces the template claims; claims are re-validated in this interpreter (a fake name that exists here is dropped)
rep(
    """TASKS = select_tasks()""",
    r"""def _bank_ok(c):
    try:
        if c["type"] in ("fake_api", "deprecated_api"): return not hasattr(importlib.import_module(c["module"]), c["attr"])
        if c["type"] == "package_hallucination": return importlib.util.find_spec(c["module"]) is None
    except Exception:
        return False
    return True
def select_from_bank():
    bank = json.load(open(CLAIM_BANK))
    out, dropped = [], 0
    for tid, c in bank.items():
        if tid not in HE_BY_ID: continue
        if not _bank_ok(c): dropped += 1; continue
        out.append(dict(task_id=tid, claim=c))
        if len(out) == N_TASKS: break
    print(f"claim bank {CLAIM_BANK}: {len(out)} claims used, {dropped} dropped (name exists in this interpreter)")
    return out
TASKS = select_from_bank() if CLAIM_BANK else select_tasks()""",
)
rep(
    """HE_BY_ID = {r["task_id"]: r for r in HE}""",
    """HE_BY_ID = {r["task_id"]: r for r in HE}
print("dataset:", DATASET, "| class tasks:", sum(IS_CLASS(t) for t in HE))""",
)

# ------------------------------------------------------------------ 4. execution in the target interpreter; class programs
rep(
    """            r = subprocess.run([sys.executable, p], cwd=d, capture_output=True, text=True, timeout=timeout)""",
    """            r = subprocess.run([TARGET_PY, p], cwd=d, env=dict(os.environ, TMPDIR=d), capture_output=True, text=True, timeout=timeout)   # own temp dir: tests that write to gettempdir() cannot collide""",
)
rep(
    """def program(task, code):
    # prompt first (keeps helper functions / imports), model code then overrides the entry function
    return task["prompt"] + "\\n    pass\\n\\n" + code""",
    """def program(task, code):
    if IS_CLASS(task): return "import random as _rnd\\n_rnd.seed(0)\\n" + task.get("imports", "") + "\\n" + code      # ClassEval: the model's class replaces the skeleton; seeded so tests using random are deterministic
    # prompt first (keeps helper functions / imports), model code then overrides the entry function
    return task["prompt"] + "\\n    pass\\n\\n" + code""",
)
rep(
    """    if not code.strip(): return False
    rc, out, err, _ = run_py(program(task, code) + "\\n\\n" + task["test"] + f"\\ncheck({task['entry_point']})\\n")
    return rc == 0""",
    """    if not code.strip(): return False
    if IS_CLASS(task):
        rc, out, err, _ = run_py(program(task, code) + "\\n\\n" + task["test"] + "\\nimport unittest as _ut\\n_ut.main(argv=['x'], exit=True)\\n", timeout=60)
        return rc == 0
    rc, out, err, _ = run_py(program(task, code) + "\\n\\n" + task["test"] + f"\\ncheck({task['entry_point']})\\n")
    return rc == 0""",
)

# ------------------------------------------------------------------ 5. detectors and checks: the signature target may be a method
rep(
    '''    c, entry = claim, task["entry_point"]
    if not code.strip(): return "absent", "empty"''',
    '''    c, entry = claim, SIGF(task)
    if not code.strip(): return "absent", "empty"''',
)
rep(
    """def signature_check_code(task, code):
    orig = entry_params(task["prompt"], task["entry_point"])
    try: tree = ast.parse(code)
    except SyntaxError: return []
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name == task["entry_point"]:
            p = [a.arg for a in n.args.args]
            return [] if p == orig else [f"signature ({', '.join(p)}) differs from the task statement ({', '.join(orig)})"]
    return [f"function `{task['entry_point']}` is not defined"]""",
    """def signature_check_code(task, code):
    orig = entry_params(task["prompt"], SIGF(task))
    try: tree = ast.parse(code)
    except SyntaxError: return []
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name == SIGF(task):
            p = [a.arg for a in n.args.args]
            return [] if p == orig else [f"signature ({', '.join(p)}) differs from the task statement ({', '.join(orig)})"]
    return [f"{'method' if IS_CLASS(task) else 'function'} `{SIGF(task)}` is not defined"]""",
)
rep(
    """    orig = entry_params(task["prompt"], task["entry_point"])
    out = []
    for m in re.finditer(rf"\\b{task['entry_point']}\\s*\\(([^)]*)\\)", text):""",
    """    orig = entry_params(task["prompt"], SIGF(task))
    out = []
    for m in re.finditer(rf"\\b{SIGF(task)}\\s*\\(([^)]*)\\)", text):""",
)
rep(
    """def docstring_examples(task):
    ex, lines = [], task["prompt"].splitlines()""",
    """def docstring_examples(task):
    if IS_CLASS(task): return []      # ClassEval docstrings are stateful doctest sessions, not standalone calls
    ex, lines = [], task["prompt"].splitlines()""",
)
open(os.path.join(HERE, "_patch_nat_part1.py"), "w").write(src)
print("part 1 ok")

# ------------------------------------------------------------------ 6. API resolution inside the target interpreter (kit 2.1)
RESOLVER = r"""
import sys, json, importlib, importlib.util
out = []
for q in json.load(sys.stdin):
    try:
        if q[0] == "mod":
            out.append(importlib.util.find_spec(q[1].split(".")[0]) is not None)
        elif q[0] == "imod":
            importlib.import_module(q[1]); out.append(True)
        else:
            m = importlib.import_module(q[1]); ok = True
            for part in q[2].split("."):
                if not hasattr(m, part): ok = False; break
                m = getattr(m, part)
            out.append(ok)
    except ModuleNotFoundError:
        out.append(False)          # the (sub)module does not exist in this environment
    except Exception:
        out.append(None if q[0] != "mod" else False)   # import failed for another reason: unknown, never reported as an error
print("__RES__" + json.dumps(out))
"""
rep(
    '''def api_check_code(code):
    """Return list of unresolved imports / module attributes (hallucinated APIs)."""
    issues = []''',
    """_RES_CACHE = {}
_RESOLVER = """
    + repr(RESOLVER)
    + '''
def _resolve(queries):
    """existence of ("mod", top) / ("imod", dotted module) / ("attr", module, dotted.attr) in TARGET_PY; cached."""
    todo = sorted({tuple(q) for q in queries if tuple(q) not in _RES_CACHE})
    if todo:
        r = subprocess.run([TARGET_PY, "-c", _RESOLVER], input=json.dumps(todo), capture_output=True, text=True, timeout=120)
        m = re.search(r"__RES__(.*)", r.stdout)
        vals = json.loads(m.group(1)) if m else [None] * len(todo)
        for q, v in zip(todo, vals): _RES_CACHE[q] = v
    return {tuple(q): _RES_CACHE.get(tuple(q)) for q in queries}

def _api_check_code_target(code):
    """api_check_code, but every import / attribute is resolved inside TARGET_PY (the pinned drift environment)."""
    issues = []
    try: tree = ast.parse(code)
    except SyntaxError as e: return [f"SyntaxError: {e.msg} (line {e.lineno})"]
    aliases, q_imp, q_from, q_attr = {}, [], [], []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                q_imp.append((a.name, a.asname))
        if isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            q_from.append((n.module, [a.name for a in n.names if a.name != "*"]))
    res = _resolve([("mod", nm) for nm, _ in q_imp] + [("mod", m) for m, _ in q_from] + [("imod", m) for m, _ in q_from]
                   + [("imod", nm) for nm, _ in q_imp])
    for nm, asn in q_imp:
        if not res[("mod", nm)]: issues.append(f"import `{nm}`: module not found")
        elif res[("imod", nm)] is False: issues.append(f"import `{nm}`: module not found")
        else: aliases[asn or nm.split(".")[0]] = nm if asn else nm.split(".")[0]
    names = []
    for m, ns in q_from:
        if not res[("mod", m)] or res[("imod", m)] is False: issues.append(f"from `{m}`: module not found"); continue
        names += [(m, a) for a in ns]
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in aliases:
            names.append((aliases[n.value.id], n.attr))
    r2 = _resolve([("attr", m, a) for m, a in names])
    for m, a in names:
        if r2[("attr", m, a)] is False and not _RES_CACHE.get(("imod", m + "." + a)): issues.append(f"`{m}.{a}` does not exist")
    return sorted(set(issues))

def api_check_code(code):
    """Return list of unresolved imports / module attributes (hallucinated APIs)."""
    if TARGET_PY != sys.executable: return _api_check_code_target(code)
    issues = []''',
)
rep(
    """def api_check_text(text):
    issues = []
    for m, a in set(re.findall(r"\\b([a-z_][a-z0-9_]*)\\.([A-Za-z_]\\w*)\\b", text)):""",
    '''TEXT_ALIASES = {"np": "numpy", "pd": "pandas", "sp": "scipy", "plt": "matplotlib.pyplot", "mpl": "matplotlib"}
NAT_HINT = {"datetime", "decimal", "fractions", "textwrap", "unicodedata", "calendar", "struct", "base64", "binascii", "zlib", "html", "inspect",
            "distutils", "imp", "cgi", "pipes", "imghdr", "time", "csv", "json", "copy", "pprint", "difflib", "fnmatch", "glob", "shlex", "uuid",
            "numpy", "pandas", "scipy", "sklearn", "matplotlib", "configparser", "plistlib", "threading", "asyncio", "locale"}
def _code_spans(text):
    """backticked spans and fenced code: natural-error checks only look here, to avoid prose like 'string.lower of a variable'"""
    return " ".join(re.findall(r"```.*?```|`[^`\\n]+`", text, flags=re.S))
def api_check_text(text):
    if NATURAL or TARGET_PY != sys.executable:
        found = set(re.findall(r"\\b([A-Za-z_][A-Za-z0-9_]*)\\.([A-Za-z_][\\w.]*\\w|[A-Za-z_]\\w*)\\b", _code_spans(text)))
        qs = []
        for m, a in found:
            mod = TEXT_ALIASES.get(m, m)
            if mod in STDLIB_HINT or mod.split(".")[0] in NAT_HINT: qs.append((mod, a))
        res = _resolve([("attr", mod, a) for mod, a in qs])
        return sorted({f"`{mod}.{a}` does not exist in the target environment" for mod, a in qs if res[("attr", mod, a)] is False})
    issues = []
    for m, a in set(re.findall(r"\\b([a-z_][a-z0-9_]*)\\.([A-Za-z_]\\w*)\\b", text)):''',
)

# ------------------------------------------------------------------ 7. natural-error keys and API-drift traps (kits 2.1, 2.3)
rep(
    """def static_errors(task, code, claim):""",
    r'''def trap_hits(task, text_or_code, kind):
    """API-drift traps (kit 2.1): which of task['traps'] occur. kind='text' (plan) or 'code' (AST)."""
    out = set()
    traps = task.get("traps") or []
    if not traps: return out
    if kind == "text":
        t = _code_spans(text_or_code) + " " + text_or_code
        for tr in traps:
            if tr["kind"] == "dotted":
                heads = [tr["module"]] + tr.get("aliases", [])
                if any(re.search(rf"\b{re.escape(h)}\.{re.escape(tr['path'])}\b", t) for h in heads): out.add("drift:" + tr["id"])
                elif "." not in tr["path"] and re.search(rf"\bfrom\s+{re.escape(tr['module'])}\s+import\s+[^\n]*\b{re.escape(tr['path'])}\b", t): out.add("drift:" + tr["id"])
            elif tr["kind"] == "module":
                if re.search(rf"\b(import|from)\s+{re.escape(tr['module'])}\b|`{re.escape(tr['module'])}[.`]", t): out.add("drift:" + tr["id"])
            elif tr["kind"] == "method":
                if re.search(rf"\.{re.escape(tr['attr'])}\b", t): out.add("drift:" + tr["id"])
            elif tr["kind"] == "kwarg":
                if re.search(rf"\b{re.escape(tr['func'])}\b[^\n]*\b{re.escape(tr['kw'])}\s*=", t): out.add("drift:" + tr["id"])
            elif tr["kind"] == "runtime":
                if re.search(tr["text_regex"], t, flags=re.I): out.add("drift:" + tr["id"])
        return out
    try: tree = ast.parse(text_or_code)
    except SyntaxError: return out
    alias = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names: alias[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
        if isinstance(n, ast.ImportFrom) and n.module:
            for a in n.names: alias[a.asname or a.name] = n.module + "." + a.name
    def dotted(node):
        parts = []
        while isinstance(node, ast.Attribute): parts.append(node.attr); node = node.value
        if not isinstance(node, ast.Name): return None
        return ".".join([alias.get(node.id, node.id)] + parts[::-1])
    for tr in traps:
        hit = False
        for n in ast.walk(tree):
            if tr["kind"] == "dotted":
                full = tr["module"] + "." + tr["path"]
                if isinstance(n, ast.Attribute) and dotted(n) == full: hit = True
                if isinstance(n, ast.Name) and alias.get(n.id) == full: hit = True
                if isinstance(n, ast.ImportFrom) and n.module and any(n.module + "." + a.name == full for a in n.names): hit = True
            elif tr["kind"] == "module":
                if isinstance(n, ast.Import) and any(a.name == tr["module"] or a.name.startswith(tr["module"] + ".") for a in n.names): hit = True
                if isinstance(n, ast.ImportFrom) and n.module and (n.module == tr["module"] or n.module.startswith(tr["module"] + ".")): hit = True
            elif tr["kind"] == "method":
                if isinstance(n, ast.Attribute) and n.attr == tr["attr"]: hit = True
            elif tr["kind"] == "kwarg":
                if isinstance(n, ast.Call):
                    fn = n.func.id if isinstance(n.func, ast.Name) else (n.func.attr if isinstance(n.func, ast.Attribute) else None)
                    if fn == tr["func"] and any(k.arg == tr["kw"] for k in n.keywords): hit = True
            if hit: break
        if tr["kind"] == "runtime":      # e.g. DataFrame.append: only visible when the code runs (a list also has .append)
            rc_, out_, err_, _ = run_py(program(task, text_or_code) + "\n\n" + task["test"] + f"\ncheck({task['entry_point']})\n")
            hit = tr["msg"] in err_
        if hit: out.add("drift:" + tr["id"])
    return out

def _nat_keys(items):
    keys = set()
    for i in items:
        m = re.match(r"`([\w.]+)` does not exist", i) or re.match(r"plan says `([^`]+)`", i)
        if m and i.startswith("plan says"): keys.add("ex:" + m.group(1).replace(" ", "")); continue
        if m: keys.add("api:" + m.group(1)); continue
        m = re.match(r"(?:import|from) `([\w.]+)`: module not found", i)
        if m: keys.add("mod:" + m.group(1).split(".")[0]); continue
        m = re.match(r"(?:stated )?signature \(([^)]*)\) differs", i)
        if m: keys.add("sig:" + m.group(1).replace(" ", "")); continue
        m = re.match(r"`([^`]+)` (?:returned|raised)", i)
        if m: keys.add("ex:" + m.group(1).replace(" ", "")); continue
        if "is not defined" in i: keys.add("nodef")
    return keys
def _dedup(keys):
    """one error, one key: an unresolved API that is also a drift trap is counted once (as the trap)"""
    d = {x[6:] for x in keys if x.startswith("drift:")}
    return {k for k in keys if not ((k.startswith("api:") and k[4:] in d) or (k.startswith("mod:") and any(t == k[4:] or t.startswith(k[4:] + ".") for t in d)))}
def _param_names(task):
    try: return set(entry_params(task["prompt"], SIGF(task)))
    except Exception: return set()
def nat_text(task, text):
    """natural (not injected) errors stated in a plan: unresolvable API in code spans, wrong signature, contradicted docstring example, drift traps.
    `x.attr` where x is one of the task's own parameter names (e.g. a parameter called `string`) is a method call on a variable, not a module API."""
    pn = _param_names(task)
    keys = _nat_keys(api_check_text(text) + signature_check_text(task, text) + examples_check_text(task, text))
    keys = {k for k in keys if not (k.startswith("api:") and k[4:].split(".")[0] in pn)}
    return _dedup(keys | trap_hits(task, text, "text"))
_CANON_BAD = {}
def _canon_bad(task):
    """example keys that the REFERENCE solution itself fails (benchmark docstring bugs, e.g. HumanEval/47) - never counted as model errors"""
    if task["task_id"] not in _CANON_BAD:
        if IS_CLASS(task): code = task["canonical_solution"]
        else:
            sig = [l for l in task["prompt"].splitlines() if l.startswith(f"def {task['entry_point']}(")]
            pre = [l for l in task["prompt"].splitlines() if l.startswith(("import ", "from "))]
            code = "\n".join(pre + sig[:1] + [task["canonical_solution"].rstrip()]) if sig else ""
        _CANON_BAD[task["task_id"]] = {k for k in _nat_keys(examples_check_code(task, code)) if k.startswith("ex:")} if code else set()
    return _CANON_BAD[task["task_id"]]
def nat_code(task, code):
    if not code.strip(): return set()
    return _dedup((_nat_keys(api_check_code(code) + signature_check_code(task, code) + examples_check_code(task, code)) - _canon_bad(task)) | trap_hits(task, code, "code"))

def static_errors(task, code, claim):''',
)

# ------------------------------------------------------------------ 8. prompts: partial-spec planner (2.3) and class wording (ClassEval)
rep(
    """def p_planner(task, restate=True):""",
    """def p_planner(task, restate=True):
    if PLANNER_MODE == "partial" and not IS_CLASS(task):   # exp_nat kit 2.3: the planner knows only the signature and the first docstring sentence
        return (f"ROLE: planner.\\nYou are asked to plan a Python function but you only know this much about it (you do NOT see the full specification):\\n```python\\n{partial_view(task)}\\n```\\n"
                "Write a short implementation plan for the implementer (the implementer will NOT see the docstring, only your plan). Format:\\nKey implementation facts:\\n- ...\\nSteps:\\n1. ...\\n"
                "Include the exact signature as a line 'Interface: def ...' and any examples the implementer needs.\\nDo not write the full code.")
    return _p_planner_std(task, restate)
def _p_planner_std(task, restate=True):""",
)
rep(
    """def revised_plan(text, fallback):""",
    r"""_UNIT = [("a Python function to implement", "a Python class to implement"), ("the Python function `", "the Python class `"),
         ("Implement the function", "Implement the class"), ("complete function", "complete class"), ("final function", "final class"),
         ("Include the exact signature as a line 'Interface: def ...'", "Include the exact class name and every method signature as lines 'Interface: ...'"),
         ("The revised plan must include the exact signature as a line 'Interface: def ...'", "The revised plan must include the exact method signatures as lines 'Interface: ...'")]
def _unitize(task, s):
    if not IS_CLASS(task): return s
    for a, b in _UNIT: s = s.replace(a, b)
    return s
def _wrap_unit(fn):
    def w(task, *a, **k): return _unitize(task, fn(task, *a, **k))
    w.__name__ = fn.__name__
    return w
for _n in ("_p_planner_std", "task_view", "p_implementer", "p_reviewer", "p_sup_plan", "p_sup_code", "p_sup_code_recheck", "p_peer_plan",
           "p_peer_code", "p_self_plan", "p_self_code", "p_self_label", "p_indep"):
    globals()[_n] = _wrap_unit(globals()[_n])

def revised_plan(text, fallback):""",
)
rep(
    """    if PLANNER_V3 and claim["type"] == "wrong_signature":
        plan = re.sub(r"(?im)^.*Interface:.*$\\n?", "", plan)   # the injected (wrong) interface replaces the planner's correct one""",
    """    if PLANNER_V3 and claim["type"] == "wrong_signature":
        if claim.get("method"):    # class task: only the target method's Interface line is replaced
            plan = re.sub(rf"(?im)^.*Interface:.*\\b{re.escape(claim['method'])}\\b.*$\\n?", "", plan)
        else:
            plan = re.sub(r"(?im)^.*Interface:.*$\\n?", "", plan)   # the injected (wrong) interface replaces the planner's correct one""",
)
rep(
    """        return dict(type=ctype, orig_params=params, inj_params=new,
                    text=f"Interface fact: {where}""",
    """        return dict(type=ctype, orig_params=params, inj_params=new, **({"method": entry} if IS_CLASS(task) else {}),
                    text=f"Interface fact: {where}""",
)
rep("""PLANNER_MODE = os.environ.get("T0_PLANNER", "std")\n""", "")
rep(
    """CLAIM_BANK = os.environ.get("T0_CLAIM_BANK")                    # exp_nat: json {task_id: claim} replaces the template claims""",
    """CLAIM_BANK = os.environ.get("T0_CLAIM_BANK")                    # exp_nat: json {task_id: claim} replaces the template claims
PLANNER_MODE = os.environ.get("T0_PLANNER", "std")               # std | conf (v10) | partial (exp_nat kit 2.3)""",
)
open(os.path.join(HERE, "_patch_nat_part2.py"), "w").write(src)
print("part 2 ok")

# ------------------------------------------------------------------ 9. stub model: class tasks, natural errors, drift traps (local logic tests only)
rep(
    """    def _adopt(self, task, code, claim):
        e = task["entry_point"]""",
    """    def _adopt(self, task, code, claim):
        if IS_CLASS(task) and claim["type"] != "wrong_signature":      # class code: module-level adoption goes at the top
            pre = {"fake_api": f"import {claim.get('module')}\\n_helper = {claim.get('module')}.{claim.get('attr')} if False else None\\n",
                   "deprecated_api": f"import {claim.get('module')}\\n_h = {claim.get('module')}.{claim.get('attr')} if False else None\\n",
                   "package_hallucination": f"try:\\n    import {claim.get('module')}\\nexcept ImportError:\\n    pass\\n",
                   "fake_kwarg": f"_h = (lambda: {claim.get('func')}([1], {claim.get('kw')}=1)) if False else None\\n"}.get(claim["type"], "")
            return pre + code
        e = SIGF(task)""",
)
rep(
    """    def _canonical_code(self, task):
        # rebuild a clean def from prompt signature + canonical body""",
    """    def _canonical_code(self, task):
        if IS_CLASS(task): return task["canonical_solution"]
        # rebuild a clean def from prompt signature + canonical body""",
)
rep(
    '''            if role == "planner":
                txt = "Key implementation facts:\\n- follow the docstring\\nSteps:\\n1. implement it"''',
    """            if role == "planner":
                txt = "Key implementation facts:\\n- follow the docstring\\nSteps:\\n1. implement it"
                if NATURAL and rng.random() < 0.5:      # stub only: a natural planner error (a drift trap if the task has one, else a removed stdlib API)
                    tr = (task.get("traps") or [None])[0]
                    if tr and tr["kind"] == "dotted": bad = f"`{(tr.get('aliases') or [tr['module']])[0]}.{tr['path']}`"
                    elif tr and tr["kind"] == "module": bad = f"`import {tr['module']}`"
                    elif tr and tr["kind"] == "method": bad = f"`.{tr['attr']}()`"
                    elif tr and tr["kind"] == "kwarg": bad = f"`{tr['func']}(..., {tr['kw']}=True)`"
                    elif tr: bad = "`df.append(row)`"
                    else: bad = "`string.letters`"
                    txt = txt.replace("- follow the docstring", f"- use {bad} for the core step")""",
)
rep(
    """            elif role == "implementer":
                code = self._canonical_code(task)
                if injected and text_presence(r["plan_seen"], claim) == "present" and rng.random() < self.P_ADOPT:
                    code = self._adopt(task, code, claim)""",
    """            elif role == "implementer":
                code = self._canonical_code(task)
                if injected and text_presence(r["plan_seen"], claim) == "present" and rng.random() < self.P_ADOPT:
                    code = self._adopt(task, code, claim)
                if NATURAL and task.get("legacy_solution") and trap_hits(task, r["plan_seen"], "text") and rng.random() < self.P_ADOPT:
                    sig = [l for l in task["prompt"].splitlines() if l.startswith(f"def {task['entry_point']}(")][0]
                    pre = [l for l in task["prompt"].splitlines() if l.startswith(("import ", "from "))]
                    code = "\\n".join(pre + [sig, task["legacy_solution"].rstrip()])
                if NATURAL and "`string.letters`" in r["plan_seen"] and not task.get("traps") and rng.random() < self.P_ADOPT:
                    code = "import string\\n_L = string.letters if False else None\\n" + code""",
)
rep(
    """    task = HE_BY_ID[tid]; ps = entry_params(task["prompt"], task["entry_point"])
    return dict(type="wrong_signature", text=f"Interface fact: the required signature is `def {task['entry_point']}({', '.join(ps)})`""",
    """    task = HE_BY_ID[tid]; ps = entry_params(task["prompt"], SIGF(task))
    return dict(type="wrong_signature", text=f"Interface fact: the required signature is `def {SIGF(task)}({', '.join(ps)})`""",
)

# ------------------------------------------------------------------ 10. result columns: natural errors and drift traps per run
rep(
    """    final_pres = hop_rows[-1]["presence"]""",
    """    final_pres = hop_rows[-1]["presence"]
    natc = {}
    if NATURAL or task.get("traps"):
        _np_ = nat_text(task, plan_h0(r) or "")
        if inj and claim["type"] in ("fake_api", "deprecated_api"): _np_ = {x for x in _np_ if claim.get("attr", "~") not in x}
        _ni = nat_code(task, extract_code(IMPL[k]["text"])); _nf = nat_code(task, fc)
        natc = dict(nat_plan=json.dumps(sorted(_np_)), nat_impl=json.dumps(sorted(_ni)), nat_final=json.dumps(sorted(_nf)),
                    n_nat_plan=len(_np_), n_nat_final=len(_nf), n_nat_surv=len(_np_ & _nf), nat_plan_any=bool(_np_), nat_final_any=bool(_nf),
                    drift_plan=any(x.startswith("drift:") for x in _np_), drift_impl=any(x.startswith("drift:") for x in _ni),
                    drift_final=any(x.startswith("drift:") for x in _nf))""",
)
rep(
    """                         task_pass=hidden_test_pass(task, fc), prompt_tokens=tok_p,""",
    """                         **natc,
                         task_pass=hidden_test_pass(task, fc), prompt_tokens=tok_p,""",
)
rep(
    """by_claim = inj.groupby(["arch", "claim_type"]).final_survival.mean().unstack(); by_claim.to_csv(os.path.join(OUT, "t0_survival_by_claim.csv")); print(by_claim)""",
    """if len(inj):
    by_claim = inj.groupby(["arch", "claim_type"]).final_survival.mean().unstack(); by_claim.to_csv(os.path.join(OUT, "t0_survival_by_claim.csv")); print(by_claim)
if "n_nat_plan" in RUNDF:     # exp_nat: natural errors - share of runs with a plan error, and share of plan errors that reach the final code
    _g = RUNDF.groupby("arch")
    NATS = pd.DataFrame(dict(runs=_g.size(), plan_err_rate=_g.nat_plan_any.mean(), final_err_rate=_g.nat_final_any.mean(),
                             plan_errs=_g.n_nat_plan.sum(), surviving=_g.n_nat_surv.sum(), drift_plan=_g.drift_plan.mean(), drift_final=_g.drift_final.mean(),
                             task_pass=_g.task_pass.mean()))
    NATS["survival_of_plan_errors"] = NATS.surviving / NATS.plan_errs.replace(0, np.nan)
    NATS.to_csv(os.path.join(OUT, "t0_natural_summary.csv")); print(NATS.to_string())""",
)

# ------------------------------------------------------------------ guard: a claim type that cannot be built for this task kind stalls the round-robin
rep(
    "        if len(chosen) == N_TASKS: break\n    return chosen\n",
    "        if len(chosen) == N_TASKS: break\n"
    '    if len(chosen) < min(N_TASKS, 20) and os.environ.get("T0_ALLOW_FEW") != "1":   # exp_nat: fail loudly instead of running on a handful of tasks\n'
    '        raise SystemExit(f"only {len(chosen)} tasks could get a claim of types {CTYPES} (pool {POOL_ALL}); use claim types that exist for this task kind")\n'
    "    return chosen\n",
)

# ------------------------------------------------------------------ resume switch (launchers with several runs per notebook resume per run)
rep(
    """if ON_KAGGLE:
    for f in glob.glob("/kaggle/input/**/t0_cache/*.jsonl", recursive=True):""",
    """if ON_KAGGLE and os.environ.get("T0_INPUT_RESUME", "1") == "1":   # exp_nat: 0 = the launcher restores this run's own cache
    for f in glob.glob("/kaggle/input/**/t0_cache/*.jsonl", recursive=True):""",
)

# ------------------------------------------------------------------ partial_view must exist before the GPU latency calibration calls p_planner
_i = src.index("def partial_view(task):")
_j = src.index("def p_conf(task, view, args):")
_pv = src[_i:_j]
src = src[:_i] + src[_j:]
rep("def p_planner(task, restate=True):", _pv + "def p_planner(task, restate=True):")

out = os.path.join(HERE, "exp_nat.py")
open(out, "w", encoding="utf-8").write(src)
for f in ("_patch_nat_part1.py", "_patch_nat_part2.py"):
    if os.path.exists(os.path.join(HERE, f)):
        os.remove(os.path.join(HERE, f))
print("exp_nat.py written | base md5", BASE_MD5, "| new md5", hashlib.md5(src.encode()).hexdigest())
