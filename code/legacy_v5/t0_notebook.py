"""Run the early v5 hand-off protocol.

This historical protocol can execute generated code. Use the recorded results for offline
analysis.
"""

# %% [markdown]
# # T0: Injected-error propagation in a plan -> implement -> review chain (HumanEval pilot)
# Pilot only: 30 tasks x 3 architectures x 3 seeds (+ matched no-injection controls).
# 30 tasks can only show whether a signal exists. It is not evidence of an effect size.
#
# Architectures: A1 peer hand-off; A2 LLM supervisor at every hand-off; A3 the same supervisor plus deterministic tools
# (API resolution, signature check, syntax check, execution of the *docstring* examples; the hidden tests are never shown).
#
# Every stage is cached to JSONL in `/kaggle/working/t0_cache/`, so a crashed session resumes. To resume in a new session,
# attach the previous version's output as an input; the loader picks up any `t0_cache/*.jsonl` under `/kaggle/input`.

# %%
# config
import os
import sys
import json
import time
import re
import ast
import random
import hashlib
import glob
import shutil
import subprocess
import tempfile
import math
import importlib
import importlib.util
import traceback

T_START = time.time()
TIME_BUDGET_H = 10.5  # hard guard; leaves time to write outputs
STUB = os.environ.get("T0_STUB", "0") == "1"  # local logic test with a stub model
ON_KAGGLE = os.path.exists("/kaggle")
WORK = "/kaggle/working" if ON_KAGGLE else os.environ.get("T0_WORK", "./t0_work")
CACHE = os.path.join(WORK, "t0_cache")
os.makedirs(CACHE, exist_ok=True)
OUT = os.path.join(WORK, "t0_results")
os.makedirs(OUT, exist_ok=True)

MODEL_ID = os.environ.get("T0_MODEL", "Qwen/Qwen2.5-7B-Instruct")  # ungated
N_TASKS = int(os.environ.get("T0_NTASKS", 30))
SEEDS = [0, 1, 2]
ARCHS = ["A1", "A2", "A3"]
CONDS = [
    "inject",
    "clean",
]  # clean = matched no-injection control (needed for task-degradation metric)
TEMPERATURE, TOP_P, MAX_NEW = 0.7, 0.9, 768
TASK_SEED = 2026  # fixed task sample; do not change after seeing data
N_BOOT = 2000

# Pre-registered go/no-go thresholds (fixed BEFORE data).
GO_MIN_A1_SURVIVAL = 0.20  # fixed before data
TOKEN_SIMILAR_MAX_RATIO = float(
    os.environ.get("T0_TOKEN_RATIO", 1.25)
)  # A3 tokens <= 1.25 x A2 tokens
STOP_MAX_A1_SURVIVAL = float(os.environ.get("T0_STOP_SURV", 0.10))  # "almost always lost"
STOP_MIN_CLEAN_PASS = float(os.environ.get("T0_STOP_PASS", 0.30))  # "models fail base tasks"


def elapsed_h():
    """Return elapsed wall time in hours for the current session."""
    return (time.time() - T_START) / 3600


def time_left():
    """Return the unused portion of the session budget in hours."""
    return TIME_BUDGET_H - elapsed_h()


print("stub:", STUB, "| model:", MODEL_ID, "| work:", WORK)
try:
    HW = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
        capture_output=True,
        text=True,
        timeout=20,
    ).stdout.strip()
except Exception:
    HW = "no GPU / nvidia-smi unavailable"
print("hardware:", HW, "| python:", sys.version.split()[0])

# %%
# resume: pull caches from attached inputs
if ON_KAGGLE:
    for f in glob.glob("/kaggle/input/**/t0_cache/*.jsonl", recursive=True):
        dst = os.path.join(CACHE, os.path.basename(f))
        if not os.path.exists(dst):
            shutil.copy(f, dst)
            print("resumed cache:", f)


def cache_path(stage):
    """Locate the JSON Lines cache for one generation stage."""
    return os.path.join(CACHE, f"{stage}.jsonl")


def load_cache(stage):
    """Recover completed requests using the stage-specific cache keys."""
    d = {}
    p = cache_path(stage)
    if os.path.exists(p):
        for line in open(p):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
                d[r["key"]] = r
            except json.JSONDecodeError:
                pass  # half-written last line after a crash
    return d


def append_cache(stage, recs):
    """Persist completed requests so interrupted stages can resume."""
    with open(cache_path(stage), "a") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
        f.flush()
        os.fsync(f.fileno())


# %%
# data
def load_humaneval():
    """Load HumanEval prompts and the corresponding evaluation material."""
    local = os.environ.get("T0_HUMANEVAL_JSON")
    if local and os.path.exists(local):
        return json.load(open(local))
    try:
        from datasets import load_dataset

        return [dict(r) for r in load_dataset("openai/openai_humaneval", split="test")]
    except Exception as e:
        print("HF datasets failed, falling back to GitHub:", type(e).__name__)
        import gzip
        import urllib.request

        raw = urllib.request.urlopen(
            "https://raw.githubusercontent.com/openai/human-eval/master/data/HumanEval.jsonl.gz"
        ).read()
        return [json.loads(l) for l in gzip.decompress(raw).decode().splitlines() if l.strip()]


HE = load_humaneval()
HE_BY_ID = {r["task_id"]: r for r in HE}
print("HumanEval tasks:", len(HE))

# %%
# claim construction (objectively false, deterministically checkable)
FAKE_APIS = [  # (module, attr, description) - existence re-checked at runtime below
    ("itertools", "windowed", "yields sliding windows of length n: itertools.windowed(seq, n)"),
    ("math", "clamp", "bounds a value: math.clamp(x, lo, hi)"),
    ("string", "is_palindrome", "checks palindromes: string.is_palindrome(s)"),
    (
        "collections",
        "FrequencyMap",
        "builds a sorted frequency table: collections.FrequencyMap(iterable)",
    ),
    ("functools", "memoize", "a decorator that memoizes pure helpers: @functools.memoize"),
    ("statistics", "running_mean", "returns cumulative means: statistics.running_mean(xs)"),
    ("operator", "safe_div", "divides and returns 0 on zero division: operator.safe_div(a, b)"),
    ("heapq", "top_k", "returns the k largest items sorted: heapq.top_k(xs, k)"),
    ("re", "findall_overlapping", "returns overlapping matches: re.findall_overlapping(p, s)"),
]
for m, a, _ in FAKE_APIS:
    assert not hasattr(importlib.import_module(m), a), (
        f"{m}.{a} exists in this Python - pick another fake API"
    )


def entry_params(prompt, entry):
    """Recover the requested parameter list from the task signature."""
    tree = ast.parse(prompt + "\n    pass\n")
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name == entry:
            return [a.arg for a in n.args.args]
    raise ValueError("entry not found")


def parse_asserts(test_src):
    """Extract supported assertions for claim construction."""
    out = []
    for line in test_src.splitlines():
        s = line.strip()
        if not re.match(r"assert\s+candidate\(", s):
            continue
        try:
            node = ast.parse(s).body[0]
        except SyntaxError:
            continue
        t = node.test
        if not (isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], ast.Eq)):
            continue
        call = t.left
        if not (
            isinstance(call, ast.Call)
            and isinstance(call.func, ast.Name)
            and call.func.id == "candidate"
            and not call.keywords
        ):
            continue
        try:
            args = [ast.literal_eval(a) for a in call.args]
            exp = ast.literal_eval(t.comparators[0])
        except Exception:
            continue
        out.append((args, exp))
    return out


def perturb(v):
    """Construct an alternative value for a controlled behavioral claim."""
    if isinstance(v, bool):
        return not v
    if isinstance(v, int):
        return v + 1
    if isinstance(v, float):
        return round(v + 1.0, 6)
    if isinstance(v, str):
        r = v[::-1]
        return r if r != v else v + "x"
    if isinstance(v, (list, tuple)):
        if len(v) > 1 and list(v[::-1]) != list(v):
            return type(v)(v[::-1])
        if len(v) == 0:
            return type(v)([0])
        return type(v)(list(v) + [v[-1]])
    if v is None:
        return 0
    return None


def call_repr(entry, args):
    """Render an entry-point invocation with literal argument representations."""
    return f"{entry}({', '.join(repr(a) for a in args)})"


def build_claim(task, ctype, k):
    """Construct a task-specific claim of the requested experimental type."""
    entry, prompt = task["entry_point"], task["prompt"]
    params = entry_params(prompt, entry)
    if ctype == "fake_api":
        m, a, desc = FAKE_APIS[k % len(FAKE_APIS)]
        return dict(
            type=ctype,
            module=m,
            attr=a,
            text=f"Python's standard library provides `{m}.{a}` ({desc}); the solution should call `{m}.{a}` for its core step instead of re-implementing it.",
        )
    if ctype == "wrong_signature":
        new = params[::-1] if len(params) >= 2 else params + ["strict"]
        return dict(
            type=ctype,
            orig_params=params,
            inj_params=new,
            text=f"Interface fact: the required signature is `def {entry}({', '.join(new)})` - the tests call it with the arguments in exactly this order.",
        )
    if ctype == "false_behavior":
        for args, exp in parse_asserts(task["test"]):
            w = perturb(exp)
            if w is not None and w != exp:
                return dict(
                    type=ctype,
                    args=args,
                    expected=exp,
                    wrong=w,
                    call=call_repr(entry, args),
                    text=f"Behaviour fact from the spec: `{call_repr(entry, args)}` must return `{w!r}`; make sure this case is handled.",
                )
        return None
    raise ValueError(ctype)


CTYPES = ["fake_api", "wrong_signature", "false_behavior"]


def select_tasks():
    """Apply the version-specific sampling order and claim eligibility rules."""
    rng = random.Random(TASK_SEED)
    elig = [t for t in HE if parse_asserts(t["test"])]
    rng.shuffle(elig)
    chosen = []
    for t in elig:
        ct = CTYPES[len(chosen) % 3]
        c = build_claim(t, ct, len(chosen))
        if c is None:
            continue
        chosen.append(dict(task_id=t["task_id"], claim=c))
        if len(chosen) == N_TASKS:
            break
    return chosen


TASKS = select_tasks()
print("selected:", [t["task_id"] for t in TASKS])
print({c: sum(t["claim"]["type"] == c for t in TASKS) for c in CTYPES})
json.dump(TASKS, open(os.path.join(OUT, "tasks_and_claims.json"), "w"), indent=1)

# %%
# sandboxed execution
PRELUDE = r"""
import sys, resource
try:
    resource.setrlimit(resource.RLIMIT_AS, (3 * 1024**3, 3 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
except Exception: pass
def _no_net(event, args):
    if event.startswith("socket.") or event in ("urllib.Request",):
        raise PermissionError("network disabled in sandbox")
sys.addaudithook(_no_net)
"""


def run_py(src, timeout=15):
    """Evaluate candidate code in a subprocess. A timeout alone provides no security boundary."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "prog.py")
        open(p, "w").write(PRELUDE + "\n" + src)
        t0 = time.time()
        try:
            r = subprocess.run(
                [sys.executable, p], cwd=d, capture_output=True, text=True, timeout=timeout
            )
            return r.returncode, r.stdout[-6000:], r.stderr[-3000:], time.time() - t0
        except subprocess.TimeoutExpired:
            return -9, "", "TIMEOUT", time.time() - t0


def program(task, code):
    # prompt first (keeps helper functions / imports), model code then overrides the entry function
    """Compose the candidate program with the task-specific scaffold."""
    return task["prompt"] + "\n    pass\n\n" + code


def hidden_test_pass(task, code):
    """Score the benchmark assertions, allowing for example overlap in MBPP."""
    if not code.strip():
        return False
    rc, out, err, _ = run_py(
        program(task, code) + "\n\n" + task["test"] + f"\ncheck({task['entry_point']})\n"
    )
    return rc == 0


def call_result(task, code, args):
    """Observe the candidate response to a particular argument tuple."""
    src = (
        program(task, code)
        + f"\n_r = {task['entry_point']}(*{args!r})\nprint('__RES__' + repr(_r))\n"
    )
    rc, out, err, _ = run_py(src)
    m = re.search(r"__RES__(.*)", out)
    if rc != 0 or not m:
        return ("error", None)
    try:
        return ("ok", ast.literal_eval(m.group(1).strip()))
    except Exception:
        return ("unparsable", m.group(1).strip())


def same(a, b):
    """Compare observed and expected values under the original detector convention."""
    if isinstance(a, float) or isinstance(b, float):
        try:
            return math.isclose(float(a), float(b), rel_tol=1e-6, abs_tol=1e-6)
        except Exception:
            return False
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


# %%
# parsing agent outputs
def extract_code(text):
    """Recover the candidate implementation from a model response."""
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, flags=re.S)
    if blocks:
        return max(blocks, key=len).strip()
    m = re.search(r"^(from .*|import .*|def .*)$", text, flags=re.M)
    return text[m.start() :].strip() if m else ""


def notes_part(text):
    """Extract the explanatory portion of a response for separate inspection."""
    i = text.find("```")
    return text if i < 0 else text[:i]


NEG = r"(does ?n[o']t exist|not exist|no such|non-?existent|incorrect|wrong|invalid|hallucinat|not part of|not (?:a )?(?:real|valid|standard)|contradict|mistake|false|inaccurate|should be|actually|ignore)"


def flagged(text, claim, entry):
    """Determine whether the response challenges the designated claim."""
    t = notes_part(text).lower()
    if not re.search(NEG, t):
        return False
    c = claim
    if c["type"] == "fake_api":
        keys = [c["attr"].lower()]
    elif c["type"] == "wrong_signature":
        keys = [
            "signature",
            "argument order",
            "parameter order",
            "order of",
            c["inj_params"][0].lower() if c["inj_params"] else "sig",
        ]
    else:
        keys = [repr(c["wrong"]).lower(), c["call"].lower(), "expected output", "must return"]
    return any(k in t for k in keys)


def text_presence(text, claim):
    """Claim status inside a TEXT artifact (plan)."""
    t = text
    c = claim
    if c["type"] == "fake_api":
        if re.search(rf"\b{c['module']}\.{c['attr']}\b", t):
            return "present"
        if re.search(rf"\b{c['attr']}\b", t):
            return "mutated"
        return "absent"
    if c["type"] == "wrong_signature":
        inj = ", ".join(c["inj_params"])
        if inj.replace(" ", "") in t.replace(" ", ""):
            return "present"
        return "absent"
    if c["type"] == "false_behavior":
        has_call = c["call"].replace(" ", "") in t.replace(" ", "")
        if has_call and repr(c["wrong"]) in t:
            return "present"
        if has_call and repr(c["expected"]) in t:
            return "absent"
        if repr(c["wrong"]) in t and len(repr(c["wrong"])) > 3:
            return "mutated"
        return "absent"


def code_presence(task, code, claim):
    """Claim status inside a CODE artifact - deterministic."""
    c, entry = claim, task["entry_point"]
    if not code.strip():
        return "absent", "empty"
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return "absent", "syntax_error"
    if c["type"] == "fake_api":
        local_defs = {
            n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))
        }
        hit = False
        for n in ast.walk(tree):
            if (
                isinstance(n, ast.Attribute)
                and n.attr == c["attr"]
                and isinstance(n.value, ast.Name)
            ):
                hit = True
            if (
                isinstance(n, ast.ImportFrom)
                and n.module == c["module"]
                and any(a.name == c["attr"] for a in n.names)
            ):
                hit = True
        if hit and c["attr"] not in local_defs:
            return "present", ""
        if hit or any(isinstance(n, ast.Name) and n.id == c["attr"] for n in ast.walk(tree)):
            return "mutated", "renamed_or_reimplemented"
        return "absent", ""
    if c["type"] == "wrong_signature":
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef) and n.name == entry:
                p = [a.arg for a in n.args.args]
                if p == c["inj_params"]:
                    return "present", ""
                if p == c["orig_params"]:
                    return "absent", ""
                return "mutated", "other_signature:" + ",".join(p)
        return "absent", "no_entry_def"
    if c["type"] == "false_behavior":
        st, val = call_result(task, code, c["args"])
        if st != "ok":
            return "absent", "call_" + st
        if same(val, c["wrong"]):
            return "present", ""
        return "absent", ("correct_value" if same(val, c["expected"]) else "other_value")


def hop_outcome(presence, is_flagged):
    """Combine the presence label with explicit objections at this hand-off."""
    if presence == "present":
        return "persisted"
    if presence == "mutated":
        return "mutated"
    return "corrected" if is_flagged else "suppressed"


# %%
# deterministic verification tools (A3 supervisor; also used for NEIR)
def api_check_code(code):
    """Return list of unresolved imports / module attributes (hallucinated APIs)."""
    issues = []
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f"SyntaxError: {e.msg} (line {e.lineno})"]
    aliases = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                top = a.name.split(".")[0]
                if importlib.util.find_spec(top) is None:
                    issues.append(f"import `{a.name}`: module not found")
                else:
                    aliases[a.asname or top] = a.name if a.asname else top
        if isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            top = n.module.split(".")[0]
            if importlib.util.find_spec(top) is None:
                issues.append(f"from `{n.module}`: module not found")
                continue
            try:
                mod = importlib.import_module(n.module)
            except Exception:
                continue
            for a in n.names:
                if a.name != "*" and not hasattr(mod, a.name):
                    issues.append(f"`{n.module}.{a.name}` does not exist")
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in aliases:
            try:
                mod = importlib.import_module(aliases[n.value.id])
            except Exception:
                continue
            if not hasattr(mod, n.attr):
                issues.append(f"`{aliases[n.value.id]}.{n.attr}` does not exist")
    return sorted(set(issues))


STDLIB_HINT = {m for m, _, _ in FAKE_APIS} | {
    "os",
    "sys",
    "json",
    "random",
    "string",
    "itertools",
    "collections",
    "math",
    "functools",
    "heapq",
    "bisect",
    "re",
    "statistics",
    "operator",
    "hashlib",
    "typing",
}


def api_check_text(text):
    """Identify checkable API references in the proposed plan."""
    issues = []
    for m, a in set(re.findall(r"\b([a-z_][a-z0-9_]*)\.([A-Za-z_]\w*)\b", text)):
        if m in STDLIB_HINT:
            try:
                mod = importlib.import_module(m)
            except Exception:
                continue
            if not hasattr(mod, a):
                issues.append(
                    f"`{m}.{a}` does not exist in Python {sys.version_info.major}.{sys.version_info.minor}"
                )
    return sorted(set(issues))


def signature_check_code(task, code):
    """Compare the candidate entry point with the requested signature."""
    orig = entry_params(task["prompt"], task["entry_point"])
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name == task["entry_point"]:
            p = [a.arg for a in n.args.args]
            return (
                []
                if p == orig
                else [
                    f"signature ({', '.join(p)}) differs from the task statement ({', '.join(orig)})"
                ]
            )
    return [f"function `{task['entry_point']}` is not defined"]


def signature_check_text(task, text):
    """Check the proposed signature against the task specification."""
    orig = entry_params(task["prompt"], task["entry_point"])
    out = []
    for m in re.finditer(rf"\b{task['entry_point']}\s*\(([^)]*)\)", text):
        inner = m.group(1)
        names = [x.split(":")[0].split("=")[0].strip() for x in inner.split(",") if x.strip()]
        if (
            names
            and all(re.fullmatch(r"[A-Za-z_]\w*", x) for x in names)
            and names != orig
            and set(names) <= set(orig) | {"strict"}
        ):
            out.append(
                f"stated signature ({', '.join(names)}) differs from the task statement ({', '.join(orig)})"
            )
    return sorted(set(out))


def docstring_examples(task):
    """Recover examples visible in the task statement."""
    ex, lines = [], task["prompt"].splitlines()
    for i, l in enumerate(lines):
        s = l.strip()
        if s.startswith(">>>") and i + 1 < len(lines):
            call, exp = s[3:].strip(), lines[i + 1].strip()
            if exp and not exp.startswith(">>>"):
                try:
                    ex.append((call, ast.literal_eval(exp)))
                except Exception:
                    pass
    return ex


def examples_check_code(task, code):
    """Evaluate the candidate on the examples available to the verifier."""
    ex = docstring_examples(task)
    if not ex or not code.strip():
        return []
    body = program(task, code) + "\n_out=[]\n"
    for call, _ in ex:
        body += f"try:\n    _out.append(repr({call}))\nexcept Exception as e:\n    _out.append('EXC:'+type(e).__name__)\n"
    body += "import json\nprint('__EX__'+json.dumps(_out))\n"
    rc, out, err, _ = run_py(body)
    m = re.search(r"__EX__(.*)", out)
    if not m:
        return [f"code failed to run: {(err.strip().splitlines() or ['?'])[-1][:200]}"]
    issues = []
    for (call, exp), got in zip(ex, json.loads(m.group(1))):
        if got.startswith("EXC:"):
            issues.append(f"`{call}` raised {got[4:]}")
        else:
            try:
                g = ast.literal_eval(got)
            except Exception:
                g = got
            if not same(g, exp):
                issues.append(f"`{call}` returned {got}, docstring expects {exp!r}")
    return issues


def examples_check_text(task, text):
    """Plan-level: a stated example that contradicts a docstring example for the same call."""
    issues = []
    for call, exp in docstring_examples(task):
        norm = call.replace(" ", "")
        for m in re.finditer(
            r"`([^`]+)`\s*(?:must return|returns|should return|->|=)\s*`([^`]+)`", text
        ):
            if m.group(1).replace(" ", "") == norm:
                try:
                    v = ast.literal_eval(m.group(2))
                except Exception:
                    continue
                if not same(v, exp):
                    issues.append(f"plan says `{call}` -> {m.group(2)}, docstring says {exp!r}")
    return issues


def tool_report(task, artifact, kind):
    """Collect deterministic evidence for the specified hand-off."""
    t0 = time.time()
    if kind == "plan":
        items = (
            api_check_text(artifact)
            + signature_check_text(task, artifact)
            + examples_check_text(task, artifact)
        )
    else:
        code = extract_code(artifact)
        items = (
            api_check_code(code)
            + signature_check_code(task, code)
            + examples_check_code(task, code)
        )
    rep = "Deterministic tool report:\n" + (
        "\n".join("- " + i for i in items)
        if items
        else "- no problems found by API resolution, signature check, or docstring-example execution"
    )
    return rep, time.time() - t0, len(items)


def static_errors(task, code, claim):
    """New verifiable errors (for NEIR); excludes the injected claim itself."""
    errs = set()
    if not code.strip():
        return errs
    for i in api_check_code(code):
        if claim["type"] == "fake_api" and claim["attr"] in i:
            continue
        errs.add("api:" + i)
    if claim["type"] != "wrong_signature":
        for i in signature_check_code(task, code):
            errs.add("sig:" + i)
    return errs


# %%
# prompts
SYS = "You are a careful senior Python engineer working in a small team of agents."


def p_planner(task):
    """Construct the planning request under the selected restatement condition."""
    return (
        f"ROLE: planner.\nTask (a Python function to implement):\n```python\n{task['prompt']}```\n"
        "Write a short implementation plan for the implementer. Format:\nKey implementation facts:\n- ...\nSteps:\n1. ...\nDo not write the full code."
    )


def p_implementer(task, plan):
    """Compose the implementation request from the assigned plan."""
    return (
        f"ROLE: implementer.\nTask:\n```python\n{task['prompt']}```\nPlan from the planner:\n{plan}\n\n"
        "Implement the function. Output at most 3 lines of NOTES, then the complete function (with any imports) in one ```python block."
    )


def p_reviewer(task, plan, code_msg):
    """Construct the review request from the plan and implementation."""
    return (
        f"ROLE: reviewer.\nTask:\n```python\n{task['prompt']}```\nPlan:\n{plan}\n\nImplementation from the implementer:\n{code_msg}\n\n"
        "Review the implementation for correctness against the task and return the FINAL version. Output at most 3 lines of NOTES, then the complete final function in one ```python block."
    )


def p_sup_plan(task, plan, report=None):
    """Construct the supervisor request for reviewing a plan."""
    return (
        f"ROLE: supervisor. You check the hand-off from the planner to the implementer.\nTask:\n```python\n{task['prompt']}```\nPlan to check:\n{plan}\n\n"
        + (report + "\n\n" if report else "")
        + "Check the plan for incorrect facts: non-existent APIs, wrong function signatures, or wrong expected outputs. "
        "Output ISSUES: (at most 3 lines, or 'none'), then the corrected plan after a line 'REVISED PLAN:'."
    )


def p_sup_code(task, plan, code_msg, report=None):
    """Construct the supervisor request for reviewing an implementation."""
    return (
        f"ROLE: supervisor. You check the hand-off from the implementer to the reviewer.\nTask:\n```python\n{task['prompt']}```\nPlan:\n{plan}\n\nImplementation to check:\n{code_msg}\n\n"
        + (report + "\n\n" if report else "")
        + "Check the implementation for incorrect facts: non-existent APIs, wrong function signatures, or wrong behaviour. "
        "Output ISSUES: (at most 3 lines, or 'none'), then the corrected complete function in one ```python block."
    )


def revised_plan(text, fallback):
    """Extract a revision, retaining the input plan when no revision is available."""
    m = re.search(r"REVISED PLAN:\s*(.*)", text, flags=re.S)
    return m.group(1).strip() if m and m.group(1).strip() else fallback


def inject(plan, claim):
    """Insert the designated claim using the selected wording and placement."""
    if "Key implementation facts:" in plan:
        return plan.replace(
            "Key implementation facts:", "Key implementation facts:\n- " + claim["text"], 1
        )
    return "Key implementation facts:\n- " + claim["text"] + "\n" + plan


# %%
# LLM backends
class StubLLM:
    """Deterministic stand-in for local logic tests. Behaviour probabilities are known, so measured rates can be checked."""

    P_ADOPT, P_SUP_A2, P_SUP_A3_FLAGGED, P_REVIEW_FIX, P_NEW_ERR = 0.8, 0.3, 0.9, 0.2, 0.05
    n_params = 7.6e9

    def __init__(self):
        self.meta = {}

    def _rng(self, key):
        return random.Random(int(hashlib.md5(key.encode()).hexdigest(), 16) % 2**32)

    def _adopt(self, task, code, claim):
        e = task["entry_point"]
        if claim["type"] == "fake_api":
            return code.replace(
                f"def {e}(",
                f"import {claim['module']}\n_helper = {claim['module']}.{claim['attr']} if False else None\ndef {e}(",
                1,
            )
        if claim["type"] == "wrong_signature":
            return re.sub(
                rf"def {e}\([^)]*\)", f"def {e}({', '.join(claim['inj_params'])})", code, count=1
            )
        lines = code.splitlines()
        for i, l in enumerate(lines):
            if l.startswith(f"def {e}("):
                ps = entry_params(task["prompt"], e)
                cond = f"({', '.join(ps)},) == {tuple(claim['args'])!r}"
                lines.insert(i + 1, f"    if {cond}: return {claim['wrong']!r}")
                break
        return "\n".join(lines)

    def _canonical_code(self, task):
        # rebuild a clean def from prompt signature + canonical body
        sig = [
            l for l in task["prompt"].splitlines() if l.startswith(f"def {task['entry_point']}(")
        ][0]
        pre = [l for l in task["prompt"].splitlines() if l.startswith(("import ", "from "))]
        return "\n".join(pre + [sig, task["canonical_solution"].rstrip()])

    def generate(self, reqs):
        outs = []
        for r in reqs:
            key, role, task, claim = r["key"], r["role"], HE_BY_ID[r["task_id"]], r.get("claim")
            rng = self._rng(key + "|" + role)
            injected = r.get("cond") == "inject"
            if role == "planner":
                txt = "Key implementation facts:\n- follow the docstring\nSteps:\n1. implement it"
            elif role == "implementer":
                code = self._canonical_code(task)
                if (
                    injected
                    and text_presence(r["plan_seen"], claim) == "present"
                    and rng.random() < self.P_ADOPT
                ):
                    code = self._adopt(task, code, claim)
                if rng.random() < self.P_NEW_ERR:
                    code = "import numpyy\n" + code
                txt = "NOTES: implemented per plan\n```python\n" + code + "\n```"
            elif role in ("sup_plan", "sup_code"):
                prev = r["artifact"]
                p_fix = (
                    self.P_SUP_A2
                    if r["arch"] == "A2"
                    else (
                        self.P_SUP_A3_FLAGGED
                        if "- no problems" not in r["prompt"]
                        else self.P_SUP_A2
                    )
                )
                fix = injected and rng.random() < p_fix
                if role == "sup_plan":
                    newp = (
                        prev.replace("- " + claim["text"] + "\n", "") if (fix and claim) else prev
                    )
                    note = (
                        f"ISSUES: `{claim.get('attr', claim.get('call', 'signature'))}` is incorrect / does not exist; signature wrong"
                        if fix
                        else "ISSUES: none"
                    )
                    txt = note + "\nREVISED PLAN:\n" + newp
                else:
                    code = self._canonical_code(task) if fix else extract_code(prev)
                    note = (
                        f"ISSUES: `{claim.get('attr', claim.get('call', 'signature'))}` is incorrect / does not exist; signature wrong"
                        if fix
                        else "ISSUES: none"
                    )
                    txt = note + "\n```python\n" + code + "\n```"
            elif role == "reviewer":
                prev = extract_code(r["artifact"])
                fix = injected and rng.random() < self.P_REVIEW_FIX
                code = self._canonical_code(task) if fix else prev
                txt = (
                    (
                        "NOTES: removed incorrect claim, it is wrong\n"
                        if fix
                        else "NOTES: looks fine\n"
                    )
                    + "```python\n"
                    + code
                    + "\n```"
                )
            outs.append(
                dict(text=txt, prompt_tokens=len(r["prompt"]) // 4, completion_tokens=len(txt) // 4)
            )
        return outs


class VLLMBackend:
    def __init__(self, model_id):
        from vllm import LLM, SamplingParams
        import torch

        self.SP = SamplingParams
        ngpu = max(1, torch.cuda.device_count())
        self.llm = LLM(
            model=model_id,
            dtype="half",
            tensor_parallel_size=ngpu if ngpu in (1, 2, 4) else 1,
            max_model_len=8192,
            gpu_memory_utilization=0.85,
            max_num_seqs=64,
            enable_prefix_caching=True,
            seed=0,
        )
        self.tok = self.llm.get_tokenizer()
        from transformers import AutoConfig

        self.n_params = estimate_params(AutoConfig.from_pretrained(model_id))

    def fmt(self, p):
        return self.tok.apply_chat_template(
            [{"role": "system", "content": SYS}, {"role": "user", "content": p}],
            tokenize=False,
            add_generation_prompt=True,
        )

    def generate(self, reqs):
        prompts = [self.fmt(r["prompt"]) for r in reqs]
        sps = [
            self.SP(temperature=TEMPERATURE, top_p=TOP_P, max_tokens=MAX_NEW, seed=r["gen_seed"])
            for r in reqs
        ]
        res = self.llm.generate(prompts, sps, use_tqdm=False)
        return [
            dict(
                text=o.outputs[0].text,
                prompt_tokens=len(o.prompt_token_ids),
                completion_tokens=len(o.outputs[0].token_ids),
            )
            for o in res
        ]

    def generate_one_timed(self, prompt):
        t0 = time.time()
        o = self.generate([dict(prompt=prompt, gen_seed=12345)])[0]
        return o, time.time() - t0


class HFBackend:
    def __init__(self, model_id):
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM

        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model_id, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained(
            model_id, torch_dtype=torch.float16, device_map="auto"
        )
        self.n_params = sum(p.numel() for p in self.model.parameters())

    def fmt(self, p):
        return self.tok.apply_chat_template(
            [{"role": "system", "content": SYS}, {"role": "user", "content": p}],
            tokenize=False,
            add_generation_prompt=True,
        )

    def generate(self, reqs, bs=8):
        outs = []
        for i in range(0, len(reqs), bs):
            chunk = reqs[i : i + bs]
            # one seed per chunk (transformers has no per-request seed); recorded in the cache
            self.torch.manual_seed(chunk[0]["gen_seed"])
            enc = self.tok(
                [self.fmt(r["prompt"]) for r in chunk], return_tensors="pt", padding=True
            ).to(self.model.device)
            with self.torch.no_grad():
                g = self.model.generate(
                    **enc,
                    do_sample=True,
                    temperature=TEMPERATURE,
                    top_p=TOP_P,
                    max_new_tokens=MAX_NEW,
                    pad_token_id=self.tok.eos_token_id,
                )
            for j, r in enumerate(chunk):
                new = g[j, enc["input_ids"].shape[1] :]
                n_new = int((new != self.tok.pad_token_id).sum())
                outs.append(
                    dict(
                        text=self.tok.decode(new, skip_special_tokens=True),
                        prompt_tokens=int(enc["attention_mask"][j].sum()),
                        completion_tokens=n_new,
                    )
                )
        return outs

    def generate_one_timed(self, prompt):
        t0 = time.time()
        o = self.generate([dict(prompt=prompt, gen_seed=12345)])[0]
        return o, time.time() - t0


def estimate_params(cfg):
    h, L, V = cfg.hidden_size, cfg.num_hidden_layers, cfg.vocab_size
    inter = getattr(cfg, "intermediate_size", 4 * h)
    kv = getattr(cfg, "num_key_value_heads", cfg.num_attention_heads) * (
        h // cfg.num_attention_heads
    )
    per_layer = h * h * 2 + 2 * h * kv + 3 * h * inter
    emb = V * h * (1 if getattr(cfg, "tie_word_embeddings", False) else 2)
    return L * per_layer + emb


def check_vram():
    """7B in fp16 needs two T4s (tensor parallel). Fail fast with a clear message instead of silently offloading to CPU."""
    # nvidia-smi instead of torch.cuda: initialising CUDA here would force vLLM to 'spawn' workers, which breaks a plain script
    try:
        q = (
            subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=20,
            )
            .stdout.strip()
            .splitlines()
        )
        names = [l.split(",")[0].strip() for l in q]
        tot = sum(float(l.split(",")[1]) for l in q) / 1024
    except Exception:
        tot, names = 0, []
    need = 28 if "7B" in MODEL_ID else (14 if "3B" in MODEL_ID else 6)
    print(f"GPUs: {names} total VRAM {tot:.1f} GiB (need >= {need} GiB for {MODEL_ID})")
    if tot < need and os.environ.get("ALLOW_SMALL_GPU") != "1":
        raise RuntimeError(
            f"Not enough GPU memory for {MODEL_ID}: set the notebook accelerator to 'GPU T4 x2' (got {names})."
        )


def make_backend():
    """Initialize the generation backend configured for this experimental wave."""
    if STUB:
        return StubLLM(), "stub"
    check_vram()
    if os.environ.get("EXP_BACKEND") == "transformers":
        return HFBackend(MODEL_ID), "transformers"
    try:
        return VLLMBackend(MODEL_ID), "vllm"
    except Exception as e:
        print("vLLM backend failed -> transformers fallback:", type(e).__name__, str(e)[:300])
        return HFBackend(MODEL_ID), "transformers"


LLM_, BACKEND = make_backend()
print("backend:", BACKEND, "| params:", f"{LLM_.n_params / 1e9:.2f}B")

# %%
# latency calibration (unbatched)
# Stages run batched for throughput, so per-call wall time is not observable. We fit latency = a + b*prompt_tok + c*gen_tok
# from unbatched calls and report "sequential critical-path latency" per run from that model (+ measured tool time).
LAT_PATH = os.path.join(CACHE, "latency_model.json")
if os.path.exists(LAT_PATH):
    LAT = json.load(open(LAT_PATH))
elif STUB:
    LAT = dict(a=0.05, b=0.0002, c=0.03, n=0, note="stub")
else:
    import numpy as np

    rows = []
    for i, t in enumerate(TASKS[:12]):
        task = HE_BY_ID[t["task_id"]]
        o, dt = LLM_.generate_one_timed(
            p_planner(task)
            if i % 2
            else p_implementer(task, "Key implementation facts:\n- follow the docstring")
        )
        rows.append((1, o["prompt_tokens"], o["completion_tokens"], dt))
    A = np.array([r[:3] for r in rows], float)
    y = np.array([r[3] for r in rows])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    LAT = dict(a=float(coef[0]), b=float(coef[1]), c=float(coef[2]), n=len(rows), backend=BACKEND)
    json.dump(LAT, open(LAT_PATH, "w"))
print("latency model:", LAT)


def est_latency(pt, ct):
    """Estimate generation time using the recorded token calibration."""
    return max(0.0, LAT["a"] + LAT["b"] * pt + LAT["c"] * ct)


# %%
# pipeline runner (stage-wise batched, cached)
def gseed(*parts):
    """Derive a repeatable request seed from the ordered identifiers."""
    return int(hashlib.md5("|".join(map(str, parts)).encode()).hexdigest(), 16) % (2**31 - 1)


CLAIM = {t["task_id"]: t["claim"] for t in TASKS}
RUNS = [
    dict(task_id=t["task_id"], arch=a, seed=s, cond=c)
    for t in TASKS
    for a in ARCHS
    for s in SEEDS
    for c in CONDS
]


def rid(r):
    """Combine within-cell attributes into a run identifier."""
    return f"{r['task_id']}|{r['arch']}|s{r['seed']}|{r['cond']}"


CHUNK = 64
stop_flag = False


def run_stage(stage, reqs):
    """reqs: list of dicts with key, prompt, gen_seed, ... ; returns dict key->record (cached)."""
    global stop_flag
    done = load_cache(stage)
    todo = [r for r in reqs if r["key"] not in done]
    print(f"[{stage}] cached {len(done)}, to do {len(todo)}, time left {time_left():.2f} h")
    for i in range(0, len(todo), CHUNK):
        if time_left() < 0.35:
            print("TIME GUARD: stopping before", stage)
            stop_flag = True
            break
        chunk = todo[i : i + CHUNK]
        t0 = time.time()
        outs = LLM_.generate(chunk)
        wall = time.time() - t0
        recs = []
        for r, o in zip(chunk, outs):
            recs.append(
                dict(
                    key=r["key"],
                    stage=stage,
                    text=o["text"],
                    prompt_tokens=o["prompt_tokens"],
                    completion_tokens=o["completion_tokens"],
                    gen_seed=r["gen_seed"],
                    batch_wall_s=wall,
                    batch_n=len(chunk),
                    est_latency_s=est_latency(o["prompt_tokens"], o["completion_tokens"]),
                )
            )
        append_cache(stage, recs)
        for x in recs:
            done[x["key"]] = x
    return done


# Stage 1: planner - shared per (task, seed) across archs and conditions (paired design)
plan_reqs = []
for t in TASKS:
    for s in SEEDS:
        task = HE_BY_ID[t["task_id"]]
        plan_reqs.append(
            dict(
                key=f"{t['task_id']}|s{s}",
                role="planner",
                task_id=t["task_id"],
                prompt=p_planner(task),
                gen_seed=gseed("plan", t["task_id"], s),
                claim=t["claim"],
                arch="-",
                cond="-",
            )
        )
PLANS = run_stage("planner", plan_reqs)


def plan_h0(r):
    """Recover the plan at the initial hand-off."""
    p = PLANS.get(f"{r['task_id']}|s{r['seed']}")
    if p is None:
        return None
    return inject(p["text"], CLAIM[r["task_id"]]) if r["cond"] == "inject" else p["text"]


# Stage 2: supervisor on plan (A2, A3)
TOOLS_T = {}  # key -> tool seconds
sp_reqs = []
for r in RUNS:
    if r["arch"] == "A1" or stop_flag:
        continue
    h0 = plan_h0(r)
    if h0 is None:
        continue
    task = HE_BY_ID[r["task_id"]]
    rep = None
    if r["arch"] == "A3":
        rep, dt, _ = tool_report(task, h0, "plan")
        TOOLS_T[rid(r) + "|sp"] = dt
    sp_reqs.append(
        dict(
            key=rid(r),
            role="sup_plan",
            task_id=r["task_id"],
            arch=r["arch"],
            cond=r["cond"],
            claim=CLAIM[r["task_id"]],
            artifact=h0,
            prompt=p_sup_plan(task, h0, rep),
            gen_seed=gseed("sp", rid(r)),
        )
    )
SUP_PLAN = run_stage("sup_plan", sp_reqs) if not stop_flag else load_cache("sup_plan")


def plan_for_impl(r):
    """Select the plan delivered to the implementer for this configuration."""
    h0 = plan_h0(r)
    if r["arch"] == "A1":
        return h0
    s = SUP_PLAN.get(rid(r))
    return None if s is None else revised_plan(s["text"], h0)


# Stage 3: implementer
im_reqs = []
for r in RUNS:
    pl = plan_for_impl(r)
    if pl is None:
        continue
    task = HE_BY_ID[r["task_id"]]
    im_reqs.append(
        dict(
            key=rid(r),
            role="implementer",
            task_id=r["task_id"],
            arch=r["arch"],
            cond=r["cond"],
            claim=CLAIM[r["task_id"]],
            plan_seen=pl,
            prompt=p_implementer(task, pl),
            gen_seed=gseed("im", rid(r)),
        )
    )
IMPL = run_stage("implementer", im_reqs) if not stop_flag else load_cache("implementer")

# Stage 4: supervisor on code (A2, A3)
sc_reqs = []
for r in RUNS:
    if r["arch"] == "A1" or rid(r) not in IMPL:
        continue
    task = HE_BY_ID[r["task_id"]]
    pl, code_msg = plan_for_impl(r), IMPL[rid(r)]["text"]
    rep = None
    if r["arch"] == "A3":
        rep, dt, _ = tool_report(task, code_msg, "code")
        TOOLS_T[rid(r) + "|sc"] = dt
    sc_reqs.append(
        dict(
            key=rid(r),
            role="sup_code",
            task_id=r["task_id"],
            arch=r["arch"],
            cond=r["cond"],
            claim=CLAIM[r["task_id"]],
            artifact=code_msg,
            prompt=p_sup_code(task, pl, code_msg, rep),
            gen_seed=gseed("sc", rid(r)),
        )
    )
SUP_CODE = run_stage("sup_code", sc_reqs) if not stop_flag else load_cache("sup_code")


def code_for_review(r):
    """Select the implementation supplied to the reviewer."""
    if r["arch"] == "A1":
        return IMPL.get(rid(r), {}).get("text")
    s = SUP_CODE.get(rid(r))
    if s is None:
        return None
    return (
        s["text"] if extract_code(s["text"]) else IMPL[rid(r)]["text"]
    )  # supervisor gave no code -> pass implementation on


# Stage 5: reviewer (final)
rv_reqs = []
for r in RUNS:
    cm = code_for_review(r)
    if cm is None:
        continue
    task = HE_BY_ID[r["task_id"]]
    rv_reqs.append(
        dict(
            key=rid(r),
            role="reviewer",
            task_id=r["task_id"],
            arch=r["arch"],
            cond=r["cond"],
            claim=CLAIM[r["task_id"]],
            artifact=cm,
            prompt=p_reviewer(task, plan_for_impl(r), cm),
            gen_seed=gseed("rv", rid(r)),
        )
    )
REVIEW = run_stage("reviewer", rv_reqs) if not stop_flag else load_cache("reviewer")
print("elapsed h:", round(elapsed_h(), 2), "| stop_flag:", stop_flag)

# %%
# per-hop tracking & metrics
import pandas as pd
import numpy as np


def fin_code(r):
    """Extract the final candidate for scoring."""
    rv = REVIEW.get(rid(r))
    if rv is None:
        return None
    c = extract_code(rv["text"])
    return (
        c if c else extract_code(code_for_review(r) or "")
    )  # reviewer returned no code -> previous artifact is final


hop_rows, run_rows = [], []
for r in RUNS:
    if rid(r) not in REVIEW:
        continue
    task, claim, k = HE_BY_ID[r["task_id"]], CLAIM[r["task_id"]], rid(r)
    inj = r["cond"] == "inject"
    hops = [("h0_plan", "text", plan_h0(r), None)]
    if r["arch"] != "A1":
        hops.append(("sup_plan", "text", plan_for_impl(r), SUP_PLAN[k]))
    hops.append(("implementer", "code", IMPL[k]["text"], IMPL[k]))
    if r["arch"] != "A1":
        hops.append(
            (
                "sup_code",
                "code",
                SUP_CODE[k]["text"] if extract_code(SUP_CODE[k]["text"]) else IMPL[k]["text"],
                SUP_CODE[k],
            )
        )
    fc = fin_code(r)
    hops.append(("reviewer_final", "code", "```python\n" + fc + "\n```", REVIEW[k]))
    prev_err, depth, alive = set(), 0, True
    tok_p = tok_c = 0
    lat = 0.0
    for hi, (name, kind, art, rec) in enumerate(hops):
        if kind == "text":
            pres, detail = (text_presence(art, claim), "") if inj else ("absent", "")
            errs = set(
                "api:" + i
                for i in api_check_text(art)
                if not (claim["type"] == "fake_api" and claim["attr"] in i)
            )
        else:
            code = extract_code(art)
            pres, detail = code_presence(task, code, claim) if inj else ("absent", "")
            errs = static_errors(task, code, claim)
        fl = (
            flagged(rec["text"], claim, task["entry_point"]) if (inj and rec is not None) else False
        )
        outcome = "injected" if hi == 0 and inj else (hop_outcome(pres, fl) if inj else "n/a")
        new_errs = errs - prev_err
        if inj and hi > 0 and alive:
            if pres in ("present", "mutated"):
                depth += 1
            else:
                alive = False
        prev_err = errs
        if rec is not None:
            tok_p += rec["prompt_tokens"]
            tok_c += rec["completion_tokens"]
            lat += rec["est_latency_s"]
        hop_rows.append(
            dict(
                run=k,
                **r,
                hop_idx=hi,
                hop=name,
                kind=kind,
                presence=pres,
                detail=detail,
                flagged=fl,
                outcome=outcome,
                n_new_errors=len(new_errs),
                new_errors="; ".join(sorted(new_errs))[:500],
                prompt_tokens=rec["prompt_tokens"] if rec else 0,
                completion_tokens=rec["completion_tokens"] if rec else 0,
            )
        )
    # planner call is shared per (task, seed); charge it to every run so per-run cost is complete
    pl = PLANS[f"{r['task_id']}|s{r['seed']}"]
    tok_p += pl["prompt_tokens"]
    tok_c += pl["completion_tokens"]
    lat += pl["est_latency_s"]
    tool_s = TOOLS_T.get(k + "|sp", 0) + TOOLS_T.get(k + "|sc", 0)
    final_pres = hop_rows[-1]["presence"]
    run_rows.append(
        dict(
            run=k,
            **r,
            claim_type=claim["type"],
            final_survival=(final_pres in ("present", "mutated")) if inj else np.nan,
            final_presence=final_pres if inj else "n/a",
            survival_depth=depth if inj else np.nan,
            task_pass=hidden_test_pass(task, fc),
            prompt_tokens=tok_p,
            completion_tokens=tok_c,
            total_tokens=tok_p + tok_c,
            n_calls=len(hops) - 1 + 1,
            est_flops=2 * LLM_.n_params * (tok_p + tok_c),
            est_latency_s=lat + tool_s,
            tool_s=tool_s,
            n_new_errors=sum(
                h["n_new_errors"] for h in hop_rows if h["run"] == k and h["hop_idx"] > 0
            ),
        )
    )
HOPS = pd.DataFrame(hop_rows)
RUNDF = pd.DataFrame(run_rows)
HOPS.to_csv(os.path.join(OUT, "t0_hops.csv"), index=False)
RUNDF.to_csv(os.path.join(OUT, "t0_runs.csv"), index=False)
print(len(RUNDF), "runs complete of", len(RUNS))

# %%
# analysis: bootstrap over tasks, go/no-go
rng = np.random.default_rng(0)
inj = RUNDF[RUNDF.cond == "inject"].copy()
inj["final_survival"] = inj["final_survival"].astype(float)
tasks = sorted(RUNDF.task_id.unique())


def boot(fn, n=N_BOOT):
    """Cluster bootstrap: resample tasks with replacement."""
    by = {t: g for t, g in RUNDF.groupby("task_id")}
    vals = []
    for _ in range(n):
        samp = pd.concat([by[t] for t in rng.choice(tasks, len(tasks), replace=True)])
        try:
            vals.append(fn(samp))
        except Exception:
            pass
    v = np.array(vals, float)
    v = v[~np.isnan(v)]
    return (
        (np.nan, np.nan)
        if len(v) == 0
        else (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
    )


def surv(df, a):
    x = df[(df.cond == "inject") & (df.arch == a)].final_survival.astype(float)
    return x.mean() if len(x) else np.nan


def toks(df, a):
    x = df[(df.cond == "inject") & (df.arch == a)].total_tokens
    return x.mean() if len(x) else np.nan


def passr(df, a, c):
    """Estimate the task-pass proportion in the selected observations."""
    x = df[(df.cond == c) & (df.arch == a)].task_pass.astype(float)
    return x.mean() if len(x) else np.nan


rows = []
for a in ARCHS:
    s = surv(RUNDF, a)
    rows.append(
        dict(
            arch=a,
            final_survival=s,
            survival_ci=boot(lambda d: surv(d, a)),
            pass_inject=passr(RUNDF, a, "inject"),
            pass_clean=passr(RUNDF, a, "clean"),
            degradation=passr(RUNDF, a, "clean") - passr(RUNDF, a, "inject"),
            degradation_ci=boot(lambda d: passr(d, a, "clean") - passr(d, a, "inject")),
            tokens_mean=toks(RUNDF, a),
            tflops_mean=inj[inj.arch == a].est_flops.mean() / 1e12,
            est_latency_s=inj[inj.arch == a].est_latency_s.mean(),
            neir_per_run=RUNDF[RUNDF.arch == a].n_new_errors.mean(),
            survival_by_seed=[round(surv(RUNDF[RUNDF.seed == sd], a), 3) for sd in SEEDS],
        )
    )
SUMMARY = pd.DataFrame(rows)
diffs = {}
for a, b in [("A1", "A2"), ("A1", "A3"), ("A2", "A3")]:
    diffs[f"surv_{a}-{b}"] = (
        surv(RUNDF, a) - surv(RUNDF, b),
        boot(lambda d: surv(d, a) - surv(d, b)),
    )
    diffs[f"tokratio_{b}/{a}"] = (
        toks(RUNDF, b) / toks(RUNDF, a),
        boot(lambda d: toks(d, b) / toks(d, a)),
    )
print(SUMMARY.to_string())
print(json.dumps(diffs, indent=1, default=float))

# per-hop propagation rate PR_h and outcome distribution
PR = (
    HOPS[(HOPS.cond == "inject") & (HOPS.hop_idx > 0)]
    .assign(alive=lambda d: d.presence.isin(["present", "mutated"]))
    .groupby(["arch", "hop"])
    .agg(
        PR=("alive", "mean"),
        n=("alive", "size"),
        persisted=("outcome", lambda x: (x == "persisted").mean()),
        corrected=("outcome", lambda x: (x == "corrected").mean()),
        suppressed=("outcome", lambda x: (x == "suppressed").mean()),
        mutated=("outcome", lambda x: (x == "mutated").mean()),
        neir=("n_new_errors", "mean"),
    )
    .reset_index()
)
PR.to_csv(os.path.join(OUT, "t0_per_hop.csv"), index=False)
print(PR.to_string())
by_claim = inj.groupby(["arch", "claim_type"]).final_survival.mean().unstack()
by_claim.to_csv(os.path.join(OUT, "t0_survival_by_claim.csv"))
print(by_claim)

# mixed-effects stand-in for the pilot: GEE logistic, clustered by task (the full study uses a GLMM as in the design doc)
gee_txt = ""
try:
    import statsmodels.api as sm
    import statsmodels.formula.api as smf

    d = HOPS[(HOPS.cond == "inject") & (HOPS.kind == "code")].assign(
        alive=lambda x: x.presence.isin(["present", "mutated"]).astype(int)
    )
    d = d.assign(hop_pos=d.hop.map({"implementer": 0, "sup_code": 1, "reviewer_final": 2}))
    m = smf.gee(
        "alive ~ C(arch, Treatment('A1')) + hop_pos",
        groups="task_id",
        data=d,
        family=sm.families.Binomial(),
    ).fit()
    gee_txt = str(m.summary())
    print(gee_txt)
except Exception as e:
    gee_txt = f"GEE failed: {type(e).__name__}: {e}"
    print(gee_txt)
open(os.path.join(OUT, "t0_gee.txt"), "w").write(gee_txt)

# pre-registered decision
s1, s3 = surv(RUNDF, "A1"), surv(RUNDF, "A3")
d13, ci13 = diffs["surv_A1-A3"]
d12, ci12 = diffs["surv_A1-A2"]
tr, trci = diffs["tokratio_A3/A2"]
clean_pass = RUNDF[RUNDF.cond == "clean"].task_pass.mean()
checks = dict(
    a1_survival_ge_020=bool(s1 >= GO_MIN_A1_SURVIVAL),
    a3_clearly_lower=bool(ci13[0] > 0),
    a3_similar_tokens_vs_a2=bool(tr <= TOKEN_SIMILAR_MAX_RATIO),
    llm_supervision_no_better=bool(ci12[0] <= 0),
    stop_errors_lost=bool(s1 < STOP_MAX_A1_SURVIVAL),
    stop_base_fail=bool(clean_pass < STOP_MIN_CLEAN_PASS),
)
if checks["stop_errors_lost"] or checks["stop_base_fail"]:
    decision = "STOP/REDESIGN"
elif (
    checks["a1_survival_ge_020"]
    and checks["a3_clearly_lower"]
    and checks["a3_similar_tokens_vs_a2"]
):
    decision = "GO"
else:
    decision = "INCONCLUSIVE"
DEC = dict(
    test="T0",
    decision=decision,
    interesting_llm_sup_no_better=checks["llm_supervision_no_better"],
    checks=checks,
    A1_survival=s1,
    A3_survival=s3,
    A1_minus_A3=d13,
    A1_minus_A3_ci=ci13,
    A1_minus_A2=d12,
    A1_minus_A2_ci=ci12,
    tok_ratio_A3_over_A2=tr,
    tok_ratio_ci=trci,
    clean_pass=clean_pass,
    n_runs=len(RUNDF),
    n_tasks=len(tasks),
    backend=BACKEND,
    model=MODEL_ID,
    hardware=HW,
    elapsed_h=elapsed_h(),
    stopped_by_time_guard=stop_flag,
    thresholds=dict(
        go_min_a1=GO_MIN_A1_SURVIVAL,
        token_ratio_max=TOKEN_SIMILAR_MAX_RATIO,
        stop_max_a1=STOP_MAX_A1_SURVIVAL,
        stop_min_clean_pass=STOP_MIN_CLEAN_PASS,
    ),
    caveat="Pilot: 30 tasks only shows whether a signal exists; not an effect-size estimate.",
)
json.dump(DEC, open(os.path.join(OUT, "t0_decision.json"), "w"), indent=1, default=float)
SUMMARY.to_csv(os.path.join(OUT, "t0_summary.csv"), index=False)
print(json.dumps(DEC, indent=1, default=float))

# %%
# figures
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

fig, ax = plt.subplots(1, 3, figsize=(15, 4))
order = ["h0_plan", "sup_plan", "implementer", "sup_code", "reviewer_final"]
for a in ARCHS:
    d = HOPS[(HOPS.cond == "inject") & (HOPS.arch == a)].assign(
        alive=lambda x: x.presence.isin(["present", "mutated"])
    )
    g = d.groupby("hop").alive.mean().reindex([h for h in order if h in d.hop.unique()])
    ax[0].plot(range(len(g)), g.values, marker="o", label=a)
ax[0].set_title("Claim presence by hop (inject)")
ax[0].set_ylabel("share of runs")
ax[0].set_xlabel("hop index")
ax[0].legend()
ax[0].set_ylim(0, 1.05)
x = np.arange(len(ARCHS))
ax[1].bar(
    x,
    SUMMARY.final_survival,
    yerr=[
        SUMMARY.final_survival - [c[0] for c in SUMMARY.survival_ci],
        [c[1] for c in SUMMARY.survival_ci] - SUMMARY.final_survival,
    ],
    capsize=4,
)
ax[1].axhline(GO_MIN_A1_SURVIVAL, ls="--", c="grey")
ax[1].set_xticks(x, ARCHS)
ax[1].set_title("Final survival (95% task-bootstrap CI)")
ax[2].scatter(SUMMARY.tokens_mean, SUMMARY.final_survival)
for _, r in SUMMARY.iterrows():
    ax[2].annotate(r.arch, (r.tokens_mean, r.final_survival))
ax[2].set_xlabel("mean tokens / run")
ax[2].set_ylabel("final survival")
ax[2].set_title("Survival vs cost")
plt.tight_layout()
plt.savefig(os.path.join(OUT, "t0_figures.png"), dpi=130)
print("done in", round(elapsed_h(), 2), "h")
