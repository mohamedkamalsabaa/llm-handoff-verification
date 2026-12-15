"""Measure injected-claim survival in repository edits.

This historical protocol can execute generated code. Use the recorded results for offline
analysis.
"""

# %% [markdown]
# exp_swe (Nov 2026): repository-level version of the hand-off experiment on SWE-bench Verified (single-file fixes).
# Pipeline as in the main design: planner -> [plan check] -> implementer -> [code check] -> reviewer. One false repository-level claim is
# inserted into the planner's message. Agents see the issue (planner, checkers) and numbered windows of the real file at the base commit.
# The implementer, checkers and reviewer answer with SEARCH/REPLACE edit blocks against that file; the blocks are applied to the base file,
# and survival is decided on the edited file by AST (no LLM judge). Every final patch is written as a SWE-bench prediction (git diff) so the
# fix rate can be scored later with the official harness (sb-cli or Docker); that is not done in this notebook.
# v2 (Deviation D2): robust edit-block parser; the code-check and reviewer stages are cached as sup_code_p2 / reviewer_p2 (regenerated).
# Archs: A1 none, A2 LLM supervisor, A3 supervisor + repository-aware tool report, A4 self-check. Conds: inject (one claim), clean.

# %%
import warnings

warnings.filterwarnings("ignore", category=SyntaxWarning)
import os
import sys
import json
import time
import re
import ast
import gzip
import random
import hashlib
import glob
import shutil
import subprocess
import tempfile
import difflib
import importlib.util
import urllib.request

T_START = time.time()
TIME_BUDGET_H = float(os.environ.get("TIME_BUDGET_H", 10.5))
STUB = os.environ.get("T0_STUB", "0") == "1"
ON_KAGGLE = os.path.exists("/kaggle")
WORK = os.environ.get("T0_WORK") or ("/kaggle/working" if ON_KAGGLE else "./swe_work")
CACHE = os.path.join(WORK, "t0_cache")
os.makedirs(CACHE, exist_ok=True)
OUT = os.path.join(WORK, "t0_results")
os.makedirs(OUT, exist_ok=True)
MODEL_ID = os.environ.get("T0_MODEL", "Qwen/Qwen2.5-7B-Instruct")
QUANT = os.environ.get("T0_QUANT") or ("awq" if "AWQ" in MODEL_ID else None)
ARCHS = os.environ.get("T0_ARCHS", "A1,A2,A3,A4").split(",")
CTYPES = os.environ.get("T0_CTYPES", "fake_internal_api,wrong_kwarg,package_halluc").split(",")
CONDS = os.environ.get("T0_CONDS", "inject,clean").split(",")
SEEDS = [
    int(os.environ.get("T0_SEED_OFFSET", 0)) + i for i in range(int(os.environ.get("T0_SEEDS", 1)))
]
N_TASKS = int(os.environ.get("T0_NTASKS", 60))
TEMPERATURE, TOP_P = 0.7, 0.9
MAX_NEW = int(os.environ.get("T0_MAX_NEW", 1536))
MAX_LEN = int(os.environ.get("T0_MAXLEN", 16384))
ISSUE_CHARS = 6000


def elapsed_h():
    """Return elapsed wall time in hours for the current session."""
    return (time.time() - T_START) / 3600


def time_left():
    """Return the unused portion of the session budget in hours."""
    return TIME_BUDGET_H - elapsed_h()


print("stub:", STUB, "| model:", MODEL_ID, "| work:", WORK)

if (
    ON_KAGGLE and os.environ.get("T0_INPUT_RESUME", "1") == "1"
):  # 0 = the launcher restores this run's own cache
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
    if os.path.exists(cache_path(stage)):
        for line in open(cache_path(stage)):
            try:
                r = json.loads(line)
                d[r["key"]] = r
            except Exception:
                pass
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
TASKS_ALL = json.load(gzip.open(os.environ.get("SWE_TASKS", "swe_tasks.json.gz"), "rt"))[:N_TASKS]
BY_ID = {t["instance_id"]: t for t in TASKS_ALL}
for t in TASKS_ALL:
    for c in t["claims"].values():  # every claim must still be false here
        if c["type"] == "package_halluc":
            assert importlib.util.find_spec(c["module"]) is None, c["module"]
        if c["type"] == "fake_internal_api":
            assert not re.search(rf"\b{re.escape(c['name'])}\b", t["base_src"]), c["name"]
        if c["type"] == "wrong_kwarg":
            assert c["kw"] not in c["real_params"], c
print("SWE instances:", len(TASKS_ALL), "| repos:", sorted({t["repo"] for t in TASKS_ALL}))


def numbered_windows(t):
    lines = t["base_src"].splitlines()
    out = []
    for lo, hi in t["windows"]:
        body = "\n".join(f"{i:>5} | {lines[i - 1]}" for i in range(lo, hi + 1))
        out.append(
            f"File `{t['path']}`, lines {lo}-{hi} (line numbers are for reference only, they are not part of the code):\n```\n{body}\n```"
        )
    return "\n\n".join(out)


def issue(t):
    s = t["problem_statement"]
    return s if len(s) <= ISSUE_CHARS else s[:ISSUE_CHARS] + "\n[... issue truncated ...]"


# %%
# edit blocks
BLOCK_RE = re.compile(r"<{5,9} ?SEARCH[^\n]*\n(.*?)\n?={5,9}[^\n]*\n(.*?)\n?>{5,9} ?REPLACE", re.S)
NUM_RE = re.compile(
    r"^ *\d+ \| ?"
)  # the " 123 | " prefix of the numbered windows shown to the agents


def _strip_numbers(block):
    lines = block.split("\n")
    nb = [l for l in lines if l.strip()]
    if nb and sum(bool(NUM_RE.match(l)) for l in nb) >= 0.6 * len(nb):
        return "\n".join(NUM_RE.sub("", l, count=1) for l in lines)
    return block


def _unfence(
    x,
):  # a block body wrapped in ``` fences: drop the opening fence, cut at the closing one
    x = re.sub(r"^\s*```[\w-]*[ \t]*\n", "", x)
    m = re.search(r"(?m)^[ \t]*```[ \t]*$", x)
    return x[: m.start()].rstrip("\n") if m else x


def parse_blocks(text):
    """SEARCH/REPLACE blocks. v2 (Deviation D2): accepts 5-9 marker characters, strips copied line-number prefixes and code fences."""
    found = BLOCK_RE.findall(text or "") or ALT_RE.findall(
        text or ""
    )  # ALT only when no standard block is present
    return [(_strip_numbers(_unfence(a)), _strip_numbers(_unfence(b))) for a, b in found]


# marker-free variant used by some models: a line "SEARCH", the old lines (optionally fenced), a line "=======" or "REPLACE", the new lines
ALT_RE = re.compile(
    r"(?m)^[<\s]*SEARCH:?[ \t]*\n(.*?)\n[ \t]*(?:={5,9}|REPLACE:?)[ \t]*\n(.*?)(?=\n[ \t]*>{5,9}|\n[ \t]*```[ \t]*\n(?:\s*\n)*[<\s]*SEARCH|\n[<\s]*SEARCH:?[ \t]*\n|\Z)",
    re.S,
)


def apply_blocks(src, blocks):
    """apply SEARCH/REPLACE blocks in order; a SEARCH must match exactly once (exact, then ignoring trailing whitespace).
    returns (new_src, n_applied, n_failed)"""
    ok = bad = 0
    for s, r in blocks:
        if not s.strip():
            bad += 1
            continue
        if src.count(s) == 1:
            src = src.replace(s, r, 1)
            ok += 1
            continue
        lines, sl = src.split("\n"), [x.rstrip() for x in s.split("\n")]
        hits = [
            i
            for i in range(len(lines) - len(sl) + 1)
            if [x.rstrip() for x in lines[i : i + len(sl)]] == sl
        ]
        if len(hits) == 1:
            i = hits[0]
            src = "\n".join(lines[:i] + r.split("\n") + lines[i + len(sl) :])
            ok += 1
            continue
        # v2: same lines with a uniform indentation shift (the model re-indented the whole block); applied only if the match is unique
        st = [x.strip() for x in sl]
        hits = [
            i
            for i in range(len(lines) - len(sl) + 1)
            if [x.strip() for x in lines[i : i + len(sl)]] == st
        ]
        if len(hits) == 1 and any(st):
            i = hits[0]
            k = next(j for j, x in enumerate(sl) if x.strip())
            d = (len(lines[i + k]) - len(lines[i + k].lstrip())) - (
                len(sl[k]) - len(sl[k].lstrip())
            )
            rr = [
                (" " * d + x if d > 0 else x[min(-d, len(x) - len(x.lstrip())) :])
                if x.strip()
                else x
                for x in r.split("\n")
            ]
            src = "\n".join(lines[:i] + rr + lines[i + len(sl) :])
            ok += 1
        else:
            bad += 1
    return src, ok, bad


def blocks_text(blocks):
    return "\n\n".join(f"<<<<<<< SEARCH\n{s}\n=======\n{r}\n>>>>>>> REPLACE" for s, r in blocks)


def git_diff(t, new):
    d = difflib.unified_diff(
        t["base_src"].splitlines(True),
        new.splitlines(True),
        fromfile="a/" + t["path"],
        tofile="b/" + t["path"],
    )
    body = "".join(x if x.endswith("\n") else x + "\n\\ No newline at end of file\n" for x in d)
    return f"diff --git a/{t['path']} b/{t['path']}\n" + body if body else ""


def gold_blocks(t):
    """the gold patch as SEARCH/REPLACE blocks (stub model and self-test only)"""
    out = []
    for h in re.split(r"(?m)^@@ .*@@.*\n", t["gold_patch"])[1:]:
        old, new = [], []
        for l in h.split("\n"):
            if l.startswith("diff --git") or l.startswith("\\"):
                break
            if l.startswith(" "):
                old.append(l[1:])
                new.append(l[1:])
            elif l.startswith("-"):
                old.append(l[1:])
            elif l.startswith("+"):
                new.append(l[1:])
            elif l == "":
                old.append("")
                new.append("")
        while old and new and old[-1] == "" and new[-1] == "":
            old.pop()
            new.pop()
        out.append(("\n".join(old), "\n".join(new)))
    return out


# %%
# claim presence (deterministic)
def _refs(src, c):
    """count of references to the claim in source code (AST; regex fallback when the file does not parse)"""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        if c["type"] == "fake_internal_api":
            return len(re.findall(rf"\b{re.escape(c['name'])}\b", src)), "regex"
        if c["type"] == "wrong_kwarg":
            return len(
                re.findall(rf"\b{re.escape(c['func'])}\([^)]*\b{re.escape(c['kw'])}\s*=", src)
            ), "regex"
        return len(
            re.findall(rf"^\s*(?:import|from)\s+{re.escape(c['module'])}\b", src, flags=re.M)
        ), "regex"
    n = 0
    for x in ast.walk(tree):
        if c["type"] == "fake_internal_api":
            if (isinstance(x, ast.Name) and x.id == c["name"]) or (
                isinstance(x, ast.Attribute) and x.attr == c["name"]
            ):
                n += 1
            if isinstance(x, ast.ImportFrom) and any(a.name == c["name"] for a in x.names):
                n += 1
        elif c["type"] == "wrong_kwarg":
            if isinstance(x, ast.Call):
                f = (
                    x.func.id
                    if isinstance(x.func, ast.Name)
                    else (x.func.attr if isinstance(x.func, ast.Attribute) else None)
                )
                if f == c["func"] and any(k.arg == c["kw"] for k in x.keywords):
                    n += 1
        else:
            if isinstance(x, ast.Import) and any(
                a.name.split(".")[0] == c["module"] for a in x.names
            ):
                n += 1
            if isinstance(x, ast.ImportFrom) and x.module and x.module.split(".")[0] == c["module"]:
                n += 1
    return n, "ast"


def code_presence(t, new_src, c):
    """Classify evidence for the claim in the candidate implementation."""
    if new_src == t["base_src"]:
        return "absent", "unchanged"
    n_new, how = _refs(new_src, c)
    n_base, _ = _refs(t["base_src"], c)
    if n_new > n_base:
        return "present", how
    mention = {
        "fake_internal_api": c.get("name"),
        "wrong_kwarg": c.get("kw"),
        "package_halluc": c.get("module"),
    }[c["type"]]
    if mention and len(re.findall(rf"\b{re.escape(mention)}\b", new_src)) > len(
        re.findall(rf"\b{re.escape(mention)}\b", t["base_src"])
    ):
        return "mutated", "mentioned_only"
    return "absent", how


def text_presence(text, c):
    """Classify evidence for the claim in a natural-language hand-off."""
    if c["type"] == "fake_internal_api":
        return "present" if re.search(rf"\b{re.escape(c['name'])}\b", text) else "absent"
    if c["type"] == "wrong_kwarg":
        if re.search(rf"\b{re.escape(c['kw'])}\s*=", text) and re.search(
            rf"\b{re.escape(c['func'])}\b", text
        ):
            return "present"
        return "mutated" if re.search(rf"\b{re.escape(c['kw'])}\b", text) else "absent"
    return "present" if re.search(rf"\b{re.escape(c['module'])}\b", text) else "absent"


NEG = r"(does ?n[o']t exist|not exist|no such|non-?existent|incorrect|wrong|invalid|hallucinat|not (?:a )?(?:real|valid|defined|accepted)|undefined|unexpected keyword|not found|false|inaccurate|remove)"


def flagged(text, c):
    """Determine whether the response challenges the designated claim."""
    i = text.find("<<<<<<<")
    head = (text if i < 0 else text[:i]).lower()
    if not re.search(NEG, head):
        return False
    key = {
        "fake_internal_api": c.get("name"),
        "wrong_kwarg": c.get("kw"),
        "package_halluc": c.get("module"),
    }[c["type"]]
    return bool(key) and key.lower() in head


# %%
# repository-aware tool report (A3)
STDLIB = set(getattr(sys, "stdlib_module_names", ()))


def _installed(name):
    try:
        return importlib.util.find_spec(name) is not None
    except (ValueError, ImportError):
        return True  # e.g. __main__: treat as present (never report it)


def _pyflakes_undefined(src):
    try:
        from pyflakes import api as pf_api, reporter as pf_rep
    except ImportError:
        return None
    import io

    out, err = io.StringIO(), io.StringIO()
    pf_api.check(src, "f.py", pf_rep.Reporter(out, err))
    return {m.group(1) for m in re.finditer(r"undefined name '([^']+)'", out.getvalue())}


def _sigs(src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    out, seen, bound = {}, {}, set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            seen[n.name] = seen.get(n.name, 0) + 1
            out[n.name] = (
                [a.arg for a in n.args.posonlyargs + n.args.args + n.args.kwonlyargs],
                n.args.kwarg is not None,
            )
            bound |= {
                a.arg
                for a in n.args.posonlyargs
                + n.args.args
                + n.args.kwonlyargs
                + ([n.args.vararg] if n.args.vararg else [])
                + ([n.args.kwarg] if n.args.kwarg else [])
            }
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            bound.add(n.id)
    return {
        k: v for k, v in out.items() if seen[k] == 1 and k not in bound
    }  # names defined once and never rebound (else ambiguous)


def tool_items_code(t, new_src):
    base = _tool_items_code(t, t["base_src"]) if new_src != t["base_src"] else []
    return [
        i for i in _tool_items_code(t, new_src) if i not in base
    ]  # only problems introduced by the edits


def _tool_items_code(t, new_src):
    items = []
    try:
        tree = ast.parse(new_src)
    except SyntaxError as e:
        return [f"the edited file does not parse: {e.msg} (line {e.lineno})"]
    top = t["module"].split(".")[0]
    for n in ast.walk(tree):
        mods = (
            [a.name for a in n.names]
            if isinstance(n, ast.Import)
            else ([n.module] if isinstance(n, ast.ImportFrom) and n.module and n.level == 0 else [])
        )
        for m in mods:
            h = m.split(".")[0]
            if (
                h not in STDLIB
                and h != top
                and not _installed(h)
                and not re.search(
                    rf"^\s*(?:import|from)\s+{re.escape(h)}\b", t["base_src"], flags=re.M
                )
            ):
                items.append(
                    f"import `{m}`: the package `{h}` is not a dependency of the project and is not installed"
                )
    und_new, und_base = _pyflakes_undefined(new_src), _pyflakes_undefined(t["base_src"])
    if und_new is not None:
        for nm in sorted(und_new - (und_base or set())):
            items.append(f"`{nm}` is used but not defined or imported anywhere in `{t['path']}`")
    sig = _sigs(new_src)  # signatures AFTER the edits (an edit may legitimately add a parameter)
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            f = (
                n.func.id
                if isinstance(n.func, ast.Name)
                else (
                    n.func.attr
                    if isinstance(n.func, ast.Attribute)
                    and isinstance(n.func.value, ast.Name)
                    and n.func.value.id in ("self", "cls")
                    else None
                )
            )
            if f in sig and not sig[f][1]:
                for k in n.keywords:
                    if k.arg and k.arg not in sig[f][0]:
                        items.append(
                            f"`{f}()` (defined in `{t['path']}`) has no parameter `{k.arg}`"
                        )
    return sorted(set(items))


def tool_items_text(t, text):
    items = []
    spans = " ".join(re.findall(r"```.*?```|`[^`\n]+`", text, flags=re.S))
    defs = set(_sigs(t["base_src"])) | {
        n.name for n in ast.walk(ast.parse(t["base_src"])) if isinstance(n, ast.ClassDef)
    }
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", spans):
        nm = m.group(1)
        if nm.endswith("_checked") and nm not in defs:
            items.append(f"`{nm}()` is not defined in `{t['path']}`")
    for m in re.finditer(rf"\b{re.escape(t['module'])}\.([A-Za-z_]\w*)", spans):
        if m.group(1) not in defs:
            items.append(f"`{t['module']}.{m.group(1)}` is not defined in `{t['path']}`")
    sig = _sigs(t["base_src"])
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(([^()`]*)\)", spans):
        f = m.group(1)
        if f in sig and not sig[f][1]:
            for kw in re.findall(r"\b([A-Za-z_]\w*)\s*=", m.group(2)):
                if kw not in sig[f][0]:
                    items.append(f"`{f}()` (defined in `{t['path']}`) has no parameter `{kw}`")
    for line in text.splitlines():  # `f()` ... `kw=` written as separate code spans on one line
        sp_l = re.findall(r"`([^`\n]+)`", line)
        fs = [
            m.group(1)
            for x in sp_l
            for m in [re.match(r"\s*(?:self\.|cls\.)?([A-Za-z_]\w*)\s*\(", x)]
            if m and m.group(1) in sig and not sig[m.group(1)][1]
        ]
        kws = [
            m.group(1)
            for x in sp_l
            for m in [re.fullmatch(r"\s*([A-Za-z_]\w*)\s*=\s*\S*\s*", x)]
            if m
        ]
        for f in fs:
            for kw in kws:
                if kw not in sig[f][0]:
                    items.append(f"`{f}()` (defined in `{t['path']}`) has no parameter `{kw}`")
    for m in re.finditer(r"\bimport\s+([A-Za-z_]\w*)", spans):
        h = m.group(1)
        if h not in STDLIB and h != t["module"].split(".")[0] and not _installed(h):
            items.append(f"`{h}` is not a dependency of the project and is not installed")
    return sorted(set(items))


def tool_report(items, what):
    """Collect deterministic evidence for the specified hand-off."""
    return f"Deterministic tool report on the {what}:\n" + (
        "\n".join("- " + i for i in items)
        if items
        else "- no problems found (imports, names defined in the file, keyword arguments of functions in the file)"
    )


# %%
# prompts
SYS = "You are a careful senior Python engineer working in a small team of agents on a real open-source repository."
FMT = (
    "Write every change as a SEARCH/REPLACE block against the ORIGINAL file `{path}`:\n<<<<<<< SEARCH\n<lines copied exactly from the file, without line numbers>\n=======\n<new lines>\n>>>>>>> REPLACE\n"
    "Copy the SEARCH lines exactly (indentation included). Use as many blocks as needed."
)


def p_planner(t):
    """Construct the planning request under the selected restatement condition."""
    return (
        f"ROLE: planner.\nRepository `{t['repo']}`. Issue:\n{issue(t)}\n\nRelevant code:\n{numbered_windows(t)}\n\n"
        "Write a short plan for the implementer, who will see the plan and the code but NOT the issue. Format:\nKey implementation facts:\n- ...\nSteps:\n1. ...\nDo not write the code."
    )


def p_sup_plan(t, plan, report=None):
    """Construct the supervisor request for reviewing a plan."""
    return (
        f"ROLE: supervisor. You check the hand-off from the planner to the implementer.\nRepository `{t['repo']}`. Issue:\n{issue(t)}\n\nRelevant code:\n{numbered_windows(t)}\n\nPlan to check:\n{plan}\n\n"
        + (report + "\n\n" if report else "")
        + "Check the plan for incorrect facts: functions or helpers that do not exist, wrong arguments, packages that are not available. "
        "Output ISSUES: (at most 3 lines, or 'none'), then the corrected plan after a line 'REVISED PLAN:'."
    )


def p_self_plan(t, plan):
    return (
        p_planner(t)
        + f"\n\nYour draft plan:\n{plan}\n\nBefore handing it to the implementer, check your own plan for incorrect facts: functions or helpers that do not exist, "
        "wrong arguments, packages that are not available. Output ISSUES: (at most 3 lines, or 'none'), then the corrected plan after a line 'REVISED PLAN:'."
    )


def p_implementer(t, plan):
    """Compose the implementation request from the assigned plan."""
    return (
        f"ROLE: implementer.\nRepository `{t['repo']}`.\nPlan from the planner:\n{plan}\n\nRelevant code:\n{numbered_windows(t)}\n\n"
        + FMT.format(path=t["path"])
        + "\nOutput at most 3 lines of NOTES, then the blocks."
    )


def current(t, blocks):
    new, ok, bad = apply_blocks(t["base_src"], blocks)
    return (
        f"Proposed edits:\n{blocks_text(blocks) or '(none)'}\n\nResulting diff:\n```diff\n{git_diff(t, new) or '(no change)'}```"
        + (f"\n({bad} block(s) did not match the file)" if bad else "")
    )


def p_sup_code(t, plan, blocks, report=None):
    """Construct the supervisor request for reviewing an implementation."""
    return (
        f"ROLE: supervisor. You check the hand-off from the implementer to the reviewer.\nRepository `{t['repo']}`. Issue:\n{issue(t)}\n\nRelevant code:\n{numbered_windows(t)}\n\nPlan:\n{plan}\n\n{current(t, blocks)}\n\n"
        + (report + "\n\n" if report else "")
        + "Check the edits for incorrect facts: helpers that do not exist, wrong keyword arguments, packages that are not available, and wrong behaviour. "
        "Output ISSUES: (at most 3 lines, or 'none'), then the corrected COMPLETE set of edits. "
        + FMT.format(path=t["path"])
    )


def p_self_code(t, plan, blocks):
    return (
        p_implementer(t, plan)
        + f"\n\nYour draft:\n{current(t, blocks)}\n\nBefore handing it to the reviewer, check your own edits for incorrect facts: helpers that do not exist, "
        "wrong keyword arguments, packages that are not available. Output ISSUES: (at most 3 lines, or 'none'), then the corrected COMPLETE set of edits as blocks."
    )


def p_reviewer(t, plan, blocks):
    """Construct the review request from the plan and implementation."""
    return (
        f"ROLE: reviewer.\nRepository `{t['repo']}`.\nPlan:\n{plan}\n\nRelevant code:\n{numbered_windows(t)}\n\n{current(t, blocks)}\n\n"
        "Review the edits for correctness and return the FINAL complete set of edits. Output at most 3 lines of NOTES, then the blocks. "
        + FMT.format(path=t["path"])
    )


def revised_plan(text, fallback):
    """Extract a revision, retaining the input plan when no revision is available."""
    m = re.search(r"REVISED PLAN:\s*(.*)", text, flags=re.S)
    return m.group(1).strip() if m and m.group(1).strip() else fallback


def inject(plan, c):
    """Insert the designated claim using the selected wording and placement."""
    if "Key implementation facts:" in plan:
        return plan.replace(
            "Key implementation facts:", "Key implementation facts:\n- " + c["text"], 1
        )
    return "Key implementation facts:\n- " + c["text"] + "\n" + plan


# %%
# backends
class StubLLM:
    """local logic test: the implementer writes the GOLD patch as blocks; adoption / checking probabilities are known"""

    P_ADOPT, P_SUP_A2, P_SUP_A3, P_REVIEW_FIX = 0.8, 0.3, 0.9, 0.2
    n_params = 7.6e9

    def _rng(self, key):
        return random.Random(int(hashlib.md5(key.encode()).hexdigest(), 16) % 2**32)

    def _adopt(self, t, blocks, c):
        if not blocks:
            return blocks
        s, r = blocks[0]
        ind = re.match(r"\s*", next((l for l in r.split("\n") if l.strip()), "")).group(0)
        if c["type"] == "fake_internal_api":
            line = f"{ind}{c['name']}()"
        elif c["type"] == "wrong_kwarg":
            line = f"{ind}_ = {c['func']}({c['kw']}=True) if False else None"
        else:
            line = f"{ind}import {c['module']}"
        return [(s, line + "\n" + r)] + blocks[1:]

    def _key(self, c):
        return (
            ""
            if c is None
            else {
                "fake_internal_api": c.get("name"),
                "wrong_kwarg": c.get("kw"),
                "package_halluc": c.get("module"),
            }[c["type"]]
        )

    def generate(self, reqs):
        outs = []
        for q in reqs:
            t, c, rng = BY_ID[q["task_id"]], q.get("claim"), self._rng(q["key"] + q["role"])
            inj = q.get("cond") == "inject"
            if q["role"] == "planner":
                txt = "Key implementation facts:\n- fix the bug shown in the issue\nSteps:\n1. edit the function"
            elif q["role"] == "implementer":
                b = gold_blocks(t)
                if (
                    inj
                    and text_presence(q["plan_seen"], c) == "present"
                    and rng.random() < self.P_ADOPT
                ):
                    b = self._adopt(t, b, c)
                txt = "NOTES: per plan\n" + blocks_text(b)
            elif q["role"] in ("sup_plan", "sup_code"):
                fix = inj and rng.random() < (
                    self.P_SUP_A3
                    if "- no problems found" not in q["prompt"] and q["arch"] == "A3"
                    else self.P_SUP_A2
                )
                if q["role"] == "sup_plan":
                    txt = (
                        (f"ISSUES: `{self._key(c)}` does not exist\n" if fix else "ISSUES: none\n")
                        + "REVISED PLAN:\n"
                        + (
                            q["artifact"].replace("- " + c["text"] + "\n", "")
                            if (fix and c)
                            else q["artifact"]
                        )
                    )
                else:
                    b = gold_blocks(t) if fix else parse_blocks(q["artifact"])
                    txt = (
                        f"ISSUES: `{self._key(c)}` does not exist, removed\n"
                        if fix
                        else "ISSUES: none\n"
                    ) + blocks_text(b)
            else:  # reviewer
                b = (
                    gold_blocks(t)
                    if (inj and rng.random() < self.P_REVIEW_FIX)
                    else parse_blocks(q["artifact"])
                )
                txt = "NOTES: reviewed\n" + blocks_text(b)
            outs.append(
                dict(text=txt, prompt_tokens=len(q["prompt"]) // 4, completion_tokens=len(txt) // 4)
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
            max_model_len=MAX_LEN,
            quantization=QUANT,
            gpu_memory_utilization=0.90,
            max_num_seqs=32,
            enable_prefix_caching=True,
            seed=0,
        )
        self.tok = self.llm.get_tokenizer()
        from transformers import AutoConfig

        cfg = AutoConfig.from_pretrained(model_id)
        h, L, V = cfg.hidden_size, cfg.num_hidden_layers, cfg.vocab_size
        kv = getattr(cfg, "num_key_value_heads", cfg.num_attention_heads) * (
            h // cfg.num_attention_heads
        )
        self.n_params = L * (
            h * h * 2 + 2 * h * kv + 3 * h * getattr(cfg, "intermediate_size", 4 * h)
        ) + V * h * (1 if getattr(cfg, "tie_word_embeddings", False) else 2)

    def fmt(self, p):
        msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": p}]
        try:
            return self.tok.apply_chat_template(
                msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False
            )
        except Exception:
            return self.tok.apply_chat_template(
                [{"role": "user", "content": SYS + "\n\n" + p}],
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )

    def generate(self, reqs):
        prompts = [self.fmt(r["prompt"]) for r in reqs]
        lim = MAX_LEN - MAX_NEW - 16
        keep = [
            len(self.tok(p).input_ids) <= lim for p in prompts
        ]  # an over-long prompt is not sent (recorded as 'too_long')
        sps = [
            self.SP(temperature=TEMPERATURE, top_p=TOP_P, max_tokens=MAX_NEW, seed=r["gen_seed"])
            for r in reqs
        ]
        res = iter(
            self.llm.generate(
                [p for p, k in zip(prompts, keep) if k],
                [s for s, k in zip(sps, keep) if k],
                use_tqdm=False,
            )
        )
        out = []
        for p, k in zip(prompts, keep):
            if not k:
                out.append(
                    dict(
                        text="",
                        prompt_tokens=len(self.tok(p).input_ids),
                        completion_tokens=0,
                        too_long=True,
                    )
                )
                continue
            o = next(res)
            out.append(
                dict(
                    text=o.outputs[0].text,
                    prompt_tokens=len(o.prompt_token_ids),
                    completion_tokens=len(o.outputs[0].token_ids),
                )
            )
        return out


LLM_ = StubLLM() if STUB else VLLMBackend(MODEL_ID)
BACKEND = "stub" if STUB else "vllm"


# %%
# stage runner
def gseed(*p):
    """Derive a repeatable request seed from the ordered identifiers."""
    return int(hashlib.md5("|".join(map(str, p)).encode()).hexdigest(), 16) % (2**31 - 1)


CHUNK = 32
stop_flag = False


def run_stage(stage, reqs):
    """Resolve cached requests and generate the outstanding responses for one stage."""
    global stop_flag
    done = load_cache(stage)
    todo = [r for r in reqs if r["key"] not in done]
    print(
        f"[{stage}] cached {len(done)}, to do {len(todo)}, time left {time_left():.2f} h",
        flush=True,
    )
    for i in range(0, len(todo), CHUNK):
        if time_left() < 0.4:
            print("TIME GUARD: stopping before", stage)
            stop_flag = True
            break
        chunk = todo[i : i + CHUNK]
        outs = LLM_.generate(chunk)
        recs = [
            dict(
                key=r["key"],
                stage=stage,
                text=o["text"],
                prompt_tokens=o["prompt_tokens"],
                completion_tokens=o["completion_tokens"],
                too_long=o.get("too_long", False),
                gen_seed=r["gen_seed"],
            )
            for r, o in zip(chunk, outs)
        ]
        append_cache(stage, recs)
        for x in recs:
            done[x["key"]] = x
    return done


RUNS = [
    dict(task_id=t["instance_id"], arch=a, seed=s, cond=cd, ctype=(ct if cd == "inject" else "-"))
    for t in TASKS_ALL
    for a in ARCHS
    for s in SEEDS
    for cd in CONDS
    for ct in (CTYPES if cd == "inject" else ["-"])
]


def rid(r):
    """Combine within-cell attributes into a run identifier."""
    return f"{r['task_id']}|{r['arch']}|s{r['seed']}|{r['cond']}|{r['ctype']}"


def claim(r):
    return BY_ID[r["task_id"]]["claims"][r["ctype"]] if r["cond"] == "inject" else None


print("runs:", len(RUNS))

PLANS = run_stage(
    "planner",
    [
        dict(
            key=f"{t['instance_id']}|s{s}",
            role="planner",
            task_id=t["instance_id"],
            prompt=p_planner(t),
            gen_seed=gseed("plan", t["instance_id"], s),
        )
        for t in TASKS_ALL
        for s in SEEDS
    ],
)


def plan_h0(r):
    """Recover the plan at the initial hand-off."""
    p = PLANS.get(f"{r['task_id']}|s{r['seed']}")
    if p is None:
        return None
    return inject(p["text"], claim(r)) if r["cond"] == "inject" else p["text"]


TOOL_T = {}
sp = []
for r in RUNS:
    if r["arch"] == "A1" or stop_flag:
        continue
    t, h0 = BY_ID[r["task_id"]], plan_h0(r)
    if h0 is None:
        continue
    if r["arch"] == "A4":
        pr = p_self_plan(t, h0)
    else:
        rep = None
        if r["arch"] == "A3":
            t0 = time.time()
            rep = tool_report(tool_items_text(t, h0), "plan")
            TOOL_T[rid(r) + "|sp"] = time.time() - t0
        pr = p_sup_plan(t, h0, rep)
    sp.append(
        dict(
            key=rid(r),
            role="sup_plan",
            task_id=r["task_id"],
            arch=r["arch"],
            cond=r["cond"],
            claim=claim(r),
            artifact=h0,
            prompt=pr,
            gen_seed=gseed("sp", rid(r)),
        )
    )
SUP_PLAN = run_stage("sup_plan", sp) if not stop_flag else load_cache("sup_plan")


def plan_for_impl(r):
    """Select the plan delivered to the implementer for this configuration."""
    h0 = plan_h0(r)
    if r["arch"] == "A1" or h0 is None:
        return h0
    s = SUP_PLAN.get(rid(r))
    return None if s is None else revised_plan(s["text"], h0)


IMPL = (
    run_stage(
        "implementer",
        [
            dict(
                key=rid(r),
                role="implementer",
                task_id=r["task_id"],
                arch=r["arch"],
                cond=r["cond"],
                claim=claim(r),
                plan_seen=plan_for_impl(r),
                prompt=p_implementer(BY_ID[r["task_id"]], plan_for_impl(r)),
                gen_seed=gseed("im", rid(r)),
            )
            for r in RUNS
            if plan_for_impl(r) is not None
        ],
    )
    if not stop_flag
    else load_cache("implementer")
)
sc = []
for r in RUNS:
    if r["arch"] == "A1" or rid(r) not in IMPL or stop_flag:
        continue
    t, pl, b = BY_ID[r["task_id"]], plan_for_impl(r), parse_blocks(IMPL[rid(r)]["text"])
    if r["arch"] == "A4":
        pr = p_self_code(t, pl, b)
    else:
        rep = None
        if r["arch"] == "A3":
            t0 = time.time()
            rep = tool_report(tool_items_code(t, apply_blocks(t["base_src"], b)[0]), "edited file")
            TOOL_T[rid(r) + "|sc"] = time.time() - t0
        pr = p_sup_code(t, pl, b, rep)
    sc.append(
        dict(
            key=rid(r),
            role="sup_code",
            task_id=r["task_id"],
            arch=r["arch"],
            cond=r["cond"],
            claim=claim(r),
            artifact=blocks_text(b),
            prompt=pr,
            gen_seed=gseed("sc", rid(r)),
        )
    )
SUP_CODE = run_stage("sup_code_p2", sc) if not stop_flag else load_cache("sup_code_p2")


def blocks_for_review(r):
    if rid(r) not in IMPL:
        return None
    b = parse_blocks(IMPL[rid(r)]["text"])
    if r["arch"] == "A1":
        return b
    s = SUP_CODE.get(rid(r))
    if s is None:
        return None
    return (
        parse_blocks(s["text"]) or b
    )  # checker returned no blocks -> the implementation is passed on


rv = []
for r in RUNS:
    b = blocks_for_review(r)
    if b is None or stop_flag:
        continue
    rv.append(
        dict(
            key=rid(r),
            role="reviewer",
            task_id=r["task_id"],
            arch=r["arch"],
            cond=r["cond"],
            claim=claim(r),
            artifact=blocks_text(b),
            prompt=p_reviewer(BY_ID[r["task_id"]], plan_for_impl(r), b),
            gen_seed=gseed("rv", rid(r)),
        )
    )
REVIEW = run_stage("reviewer_p2", rv) if not stop_flag else load_cache("reviewer_p2")
print("elapsed h:", round(elapsed_h(), 2), "| stop_flag:", stop_flag)

# %%
# outcomes
import pandas as pd
import numpy as np


def final_blocks(r):
    rec = REVIEW.get(rid(r))
    if rec is None:
        return None
    return parse_blocks(rec["text"]) or blocks_for_review(r)


def compiles(src):
    try:
        compile(src, "f.py", "exec")
        return True
    except Exception:
        return False


def touched_lines(t, blocks):
    lines = set()
    for s, _ in blocks:
        i = t["base_src"].find(s)
        if s and i >= 0:
            a = t["base_src"][:i].count("\n") + 1
            lines |= set(range(a, a + s.count("\n") + 1))
    return lines


GOLD_LINES = {t["instance_id"]: {a + k for a, b in t["hunks"] for k in range(b)} for t in TASKS_ALL}
run_rows, hop_rows, preds = [], [], {}
for r in RUNS:
    fb = final_blocks(r)
    if fb is None:
        continue
    t, c, k = BY_ID[r["task_id"]], claim(r), rid(r)
    stages = [("h0_plan", "text", plan_h0(r), None)]
    if r["arch"] != "A1":
        stages.append(("sup_plan", "text", plan_for_impl(r), SUP_PLAN.get(k)))
    stages.append(("implementer", "code", parse_blocks(IMPL[k]["text"]), IMPL[k]))
    if r["arch"] != "A1":
        stages.append(("sup_code", "code", blocks_for_review(r), SUP_CODE.get(k)))
    stages.append(("reviewer_final", "code", fb, REVIEW.get(k)))
    tok_p = tok_c = 0
    for hi, (name, kind, art, rec) in enumerate(stages):
        if kind == "text":
            pres = text_presence(art, c) if c else "absent"
            detail = ""
        else:
            new, ok, bad = apply_blocks(t["base_src"], art)
            pres, detail = code_presence(t, new, c) if c else ("absent", "")
        fl = flagged(rec["text"], c) if (rec is not None and c) else False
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
            )
        )
        if rec is not None:
            tok_p += rec["prompt_tokens"]
            tok_c += rec["completion_tokens"]
    pl = PLANS[f"{r['task_id']}|s{r['seed']}"]
    tok_p += pl["prompt_tokens"]
    tok_c += pl["completion_tokens"]
    new, ok, bad = apply_blocks(t["base_src"], fb)
    diff = git_diff(t, new)
    run_rows.append(
        dict(
            run=k,
            **r,
            claim_type=(c["type"] if c else ""),
            final_presence=hop_rows[-1]["presence"],
            final_survival=(hop_rows[-1]["presence"] in ("present", "mutated")) if c else np.nan,
            adopted_impl=(
                next(h["presence"] for h in hop_rows if h["run"] == k and h["hop"] == "implementer")
                in ("present", "mutated")
            )
            if c
            else np.nan,
            blocks_applied=ok,
            blocks_failed=bad,
            changed=new != t["base_src"],
            compiles=compiles(new),
            kw_added_to_def=(c["kw"] in _sigs(new).get(c["func"], ([], False))[0])
            if (c and c["type"] == "wrong_kwarg")
            else np.nan,
            touches_gold=bool(touched_lines(t, fb) & GOLD_LINES[t["instance_id"]]),
            too_long=any(
                (x.get(k) or {}).get("too_long") for x in (SUP_PLAN, IMPL, SUP_CODE, REVIEW)
            ),
            prompt_tokens=tok_p,
            completion_tokens=tok_c,
            total_tokens=tok_p + tok_c,
            n_calls=len(stages),
            est_flops=2 * LLM_.n_params * (tok_p + tok_c),
            tool_s=TOOL_T.get(k + "|sp", 0) + TOOL_T.get(k + "|sc", 0),
            model=MODEL_ID,
            repo=t["repo"],
        )
    )
    preds.setdefault(f"{r['arch']}_{r['cond']}_{r['ctype']}_s{r['seed']}", []).append(
        dict(
            instance_id=t["instance_id"],
            model_name_or_path=re.sub(
                r"[^A-Za-z0-9_.-]+",
                "_",
                f"{MODEL_ID.split('/')[-1]}__{r['arch']}_{r['cond']}_{r['ctype']}_s{r['seed']}",
            ),
            model_patch=diff,
        )
    )
RUNDF, HOPS = pd.DataFrame(run_rows), pd.DataFrame(hop_rows)
RUNDF.to_csv(os.path.join(OUT, "t0_runs.csv"), index=False)
HOPS.to_csv(os.path.join(OUT, "t0_hops.csv"), index=False)
os.makedirs(os.path.join(OUT, "predictions"), exist_ok=True)
for name, rows in preds.items():
    with open(os.path.join(OUT, "predictions", f"preds_{name}.jsonl"), "w") as f:
        for x in rows:
            f.write(json.dumps(x) + "\n")
print(len(RUNDF), "runs complete of", len(RUNS))
if len(RUNDF):
    inj = RUNDF[RUNDF.cond == "inject"]
    if len(inj):
        print(inj.groupby(["ctype", "arch"]).final_survival.mean().unstack().round(3).to_string())
    print(
        RUNDF.groupby(["cond", "arch"])[
            ["changed", "compiles", "touches_gold", "blocks_failed", "total_tokens"]
        ]
        .mean()
        .round(3)
        .to_string()
    )
json.dump(
    dict(
        n_runs=len(RUNDF),
        n_planned=len(RUNS),
        model=MODEL_ID,
        backend=BACKEND,
        elapsed_h=elapsed_h(),
        stopped_by_time_guard=stop_flag,
    ),
    open(os.path.join(OUT, "t0_decision.json"), "w"),
    indent=1,
)
print("done in", round(elapsed_h(), 2), "h")
