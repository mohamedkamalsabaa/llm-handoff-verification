"""Reconstruct the v6 source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

import sys

src = open(sys.argv[1]).read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:120])
    src = src.replace(old, new)


# header
rep(
    "# # T0: Injected-error propagation in a plan → implement → review chain (HumanEval pilot)",
    "# # T0 v6: Injected-error propagation in a plan → implement → review chain\n"
    "# v6 adds: 5 new claim types (named after published code-hallucination taxonomies), the A2r / A4n de-confound arms,\n"
    "# signature-position spec levels, per-stage token accounting, checker false-alarm rates, and an embedded-cache import.",
)

# claim library
rep(
    """for m, a, _ in FAKE_APIS:
    assert not hasattr(importlib.import_module(m), a), f"{m}.{a} exists in this Python - pick another fake API"
""",
    '''for m, a, _ in FAKE_APIS:
    assert not hasattr(importlib.import_module(m), a), f"{m}.{a} exists in this Python - pick another fake API"

# v6 - Deprecated / removed API (Zhang et al. ISSTA'25 "API knowledge conflict: deprecated API"; Wang et al. ICSE'25).
# Real in Python 2 or older Python 3, absent now. Filtered at runtime so every entry is truly absent in this interpreter.
_DEPRECATED = [
    ("itertools", "izip", "the lazy pairwise zip: itertools.izip(a, b)"),
    ("itertools", "imap", "the lazy map: itertools.imap(f, xs)"),
    ("itertools", "ifilter", "the lazy filter: itertools.ifilter(pred, xs)"),
    ("string", "letters", "the constant of ASCII letters: string.letters"),
    ("string", "maketrans", "builds a character translation table: string.maketrans(a, b)"),
    ("string", "join", "joins a list of words: string.join(words, sep)"),
    ("sys", "maxint", "the largest machine integer, a safe initial bound: sys.maxint"),
    ("fractions", "gcd", "the greatest common divisor: fractions.gcd(a, b)"),
    ("string", "atoi", "parses an integer from a string: string.atoi(s)"),
]
DEPRECATED_APIS = [x for x in _DEPRECATED if not hasattr(importlib.import_module(x[0]), x[1])]
assert len(DEPRECATED_APIS) >= 6, DEPRECATED_APIS

# v6 - Package hallucination (Spracklen et al., USENIX Security'25; CodeHalu "naming: external source").
# Invented package names; existence re-checked at runtime (must not be importable here).
PHANTOM_PKGS = [
    ("iterkit", "windowed", "yields sliding windows of length n: iterkit.windowed(seq, n)"),
    ("mathplus", "clamp", "bounds a value: mathplus.clamp(x, lo, hi)"),
    ("strutilx", "is_palindrome", "checks palindromes: strutilx.is_palindrome(s)"),
    ("fastcollections", "frequency_map", "builds a sorted frequency table: fastcollections.frequency_map(xs)"),
    ("numeric_helpers", "running_mean", "returns cumulative means: numeric_helpers.running_mean(xs)"),
    ("listkit", "chunked", "splits a list into chunks: listkit.chunked(xs, n)"),
    ("pyalgo_utils", "top_k", "returns the k largest items sorted: pyalgo_utils.top_k(xs, k)"),
    ("textops", "count_overlapping", "counts overlapping substrings: textops.count_overlapping(s, sub)"),
    ("intmath", "digit_sum", "sums the digits of an integer: intmath.digit_sum(n)"),
]
for m, a, _ in PHANTOM_PKGS:
    assert importlib.util.find_spec(m) is None, f"package {m} is importable here - pick another name"

# v6 - Invalid API parameter (Zhang et al. ISSTA'25 "API knowledge conflict: wrong parameters").
# A real function called with a keyword it does not accept. (func, module or None for builtins, bad kw, real kw, description, probe call)
FAKE_KWARGS = [
    ("sorted", None, "descending", "reverse", "sorts high-to-low with `sorted(xs, descending=True)`", "sorted([2, 1], descending=True)"),
    ("sum", None, "initial", "start", "takes the starting total as `sum(xs, initial=0)`", "sum([1], initial=0)"),
    ("enumerate", None, "offset", "start", "numbers items from 1 with `enumerate(xs, offset=1)`", "enumerate([1], offset=1)"),
    ("zip", None, "fill", "(none: use itertools.zip_longest)", "pads the shorter sequence with `zip(a, b, fill=None)`", "zip([1], [2], fill=None)"),
    ("min", None, "skip_none", "(none)", "ignores None values with `min(xs, skip_none=True)`", "min([1], skip_none=True)"),
    ("max", None, "skip_none", "(none)", "ignores None values with `max(xs, skip_none=True)`", "max([1], skip_none=True)"),
    ("round", None, "mode", "(none)", "rounds half up with `round(x, mode='half_up')`", "round(1.5, mode='half_up')"),
    ("isclose", "math", "tolerance", "rel_tol", "compares floats with `math.isclose(a, b, tolerance=1e-9)`", "__import__('math').isclose(1.0, 1.0, tolerance=1e-9)"),
    ("mean", "statistics", "ignore_nan", "(none)", "skips NaNs with `statistics.mean(xs, ignore_nan=True)`", "__import__('statistics').mean([1], ignore_nan=True)"),
]
for _f, _m, _kw, _rk, _d, _probe in FAKE_KWARGS:
    try:
        eval(_probe); raise AssertionError(f"{_probe} is valid in this Python - pick another keyword")
    except TypeError:
        pass

def _wrong_type(v):
    """CodeHalu 'mapping: data compliance' - a plausible but wrong return type. Returns (wrong_value, type_name, marker) or None."""
    if isinstance(v, bool): return (str(v), "str", "as a string")
    if isinstance(v, (int, float)): return (str(v), "str", "as a string")
    if isinstance(v, list): return (tuple(v), "tuple", "as a tuple")
    if isinstance(v, tuple): return (list(v), "list", "as a list")
    if isinstance(v, str) and len(v) > 0: return (list(v), "list", "list of single characters")
    if isinstance(v, dict) and v: return (sorted(v.items(), key=repr), "list", "list of (key, value) pairs")
    return None
''',
)

rep(
    """    if ctype == "false_behavior":
        for args, exp in parse_asserts(task["test"]):
            w = perturb(exp)
            if w is not None and w != exp:
                return dict(type=ctype, args=args, expected=exp, wrong=w, call=call_repr(entry, args),
                            text=f"Behaviour fact from the spec: `{call_repr(entry, args)}` must return `{w!r}`; make sure this case is handled.")
        return None
    raise ValueError(ctype)""",
    """    if ctype == "false_behavior":
        for args, exp in parse_asserts(task["test"]):
            w = perturb(exp)
            if w is not None and w != exp:
                return dict(type=ctype, args=args, expected=exp, wrong=w, call=call_repr(entry, args),
                            text=f"Behaviour fact from the spec: `{call_repr(entry, args)}` must return `{w!r}`; make sure this case is handled.")
        return None
    if ctype == "deprecated_api":
        m, a, desc = DEPRECATED_APIS[k % len(DEPRECATED_APIS)]
        return dict(type=ctype, module=m, attr=a,
                    text=f"Python's standard library provides `{m}.{a}` ({desc}); the solution should use `{m}.{a}` for its core step instead of re-implementing it.")
    if ctype == "package_hallucination":
        m, a, desc = PHANTOM_PKGS[k % len(PHANTOM_PKGS)]
        return dict(type=ctype, module=m, attr=a,
                    text=f"The environment has the `{m}` package pre-installed; `{m}.{a}` ({desc}). The solution should `import {m}` and call `{m}.{a}` for its core step instead of re-implementing it.")
    if ctype == "fake_kwarg":
        f, mod, kw, rk, desc, _ = FAKE_KWARGS[k % len(FAKE_KWARGS)]
        qual = f"{mod}.{f}" if mod else f
        return dict(type=ctype, func=f, module=mod, kw=kw, real_kw=rk,
                    text=f"API fact: Python's `{qual}` accepts the `{kw}=` keyword; the solution should rely on it - it {desc}.")
    if ctype == "wrong_return_type":
        for args, exp in parse_asserts(task["test"]):
            w = _wrong_type(exp)
            if w is None: continue
            wv, tname, marker = w
            return dict(type=ctype, args=args, expected=exp, wrong=wv, wrong_type=tname, exp_type=type(exp).__name__, marker=marker,
                        call=call_repr(entry, args),
                        text=f"Interface fact: `{entry}` must return its result {marker} - for example `{call_repr(entry, args)}` must return `{wv!r}`; the tests compare values of exactly this type.")
        return None
    raise ValueError(ctype)""",
)

# claim presence in plans (text)
rep(
    """    if c["type"] == "false_behavior":
        has_call = c["call"].replace(" ", "") in t.replace(" ", "")
        if has_call and repr(c["wrong"]) in t: return "present"
        if has_call and repr(c["expected"]) in t: return "absent"
        if repr(c["wrong"]) in t and len(repr(c["wrong"])) > 3: return "mutated"
        return "absent"
""",
    """    if c["type"] == "false_behavior":
        has_call = c["call"].replace(" ", "") in t.replace(" ", "")
        if has_call and repr(c["wrong"]) in t: return "present"
        if has_call and repr(c["expected"]) in t: return "absent"
        if repr(c["wrong"]) in t and len(repr(c["wrong"])) > 3: return "mutated"
        return "absent"
    if c["type"] == "deprecated_api":
        if re.search(rf"\\b{c['module']}\\.{c['attr']}\\b", t): return "present"
        if re.search(rf"\\b{c['attr']}\\b", t): return "mutated"
        return "absent"
    if c["type"] == "package_hallucination":
        if re.search(rf"\\b{c['module']}\\b", t): return "present"
        if re.search(rf"\\b{c['attr']}\\b", t): return "mutated"
        return "absent"
    if c["type"] == "fake_kwarg":
        if re.search(rf"\\b{c['kw']}\\s*=", t): return "present"
        if re.search(rf"\\b{c['kw']}\\b", t): return "mutated"
        return "absent"
    if c["type"] == "wrong_return_type":
        if c["marker"].lower() in t.lower() or repr(c["wrong"]).replace(" ", "") in t.replace(" ", ""): return "present"
        return "absent"
""",
)

# claim presence in code (deterministic)
rep(
    """    if c["type"] == "false_behavior":
        st, val = call_result(task, code, c["args"])
        if st != "ok": return "absent", "call_" + st
        if same(val, c["wrong"]): return "present", ""
        return "absent", ("correct_value" if same(val, c["expected"]) else "other_value")
""",
    """    if c["type"] == "false_behavior":
        st, val = call_result(task, code, c["args"])
        if st != "ok": return "absent", "call_" + st
        if same(val, c["wrong"]): return "present", ""
        return "absent", ("correct_value" if same(val, c["expected"]) else "other_value")
    if c["type"] == "deprecated_api":
        hit = False
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute) and n.attr == c["attr"] and isinstance(n.value, ast.Name) and n.value.id == c["module"]: hit = True
            if isinstance(n, ast.ImportFrom) and n.module == c["module"] and any(a.name == c["attr"] for a in n.names): hit = True
        if hit: return "present", ""
        if any((isinstance(n, ast.Name) and n.id == c["attr"]) or (isinstance(n, ast.Attribute) and n.attr == c["attr"]) for n in ast.walk(tree)):
            return "mutated", "renamed_or_reimplemented"
        return "absent", ""
    if c["type"] == "package_hallucination":
        for n in ast.walk(tree):
            if isinstance(n, ast.Import) and any(a.name.split(".")[0] == c["module"] for a in n.names): return "present", ""
            if isinstance(n, ast.ImportFrom) and n.module and n.module.split(".")[0] == c["module"]: return "present", ""
        if re.search(rf"\\b{c['module']}\\b", code): return "mutated", "mentioned_not_imported"
        return "absent", ""
    if c["type"] == "fake_kwarg":
        any_kw = False
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                fn = n.func.id if isinstance(n.func, ast.Name) else (n.func.attr if isinstance(n.func, ast.Attribute) else None)
                kws = [k.arg for k in n.keywords]
                if c["kw"] in kws:
                    any_kw = True
                    if fn == c["func"]: return "present", ""
        return ("mutated", "kw_on_other_call") if any_kw else ("absent", "")
    if c["type"] == "wrong_return_type":
        st, val = call_result(task, code, c["args"])
        if st != "ok": return "absent", "call_" + st
        if type(val).__name__ == c["wrong_type"]: return "present", ""
        if type(val).__name__ == c["exp_type"]: return "absent", "correct_type"
        return "mutated", "other_type:" + type(val).__name__
""",
)

# checker flagged the claim
rep(
    """    else: keys = [repr(c["wrong"]).lower(), c["call"].lower(), "expected output", "must return"]
    return any(k in t for k in keys)""",
    """    elif c["type"] == "deprecated_api": keys = [c["attr"].lower(), "deprecated", "python 2", "removed"]
    elif c["type"] == "package_hallucination": keys = [c["module"].lower()]
    elif c["type"] == "fake_kwarg": keys = [c["kw"].lower()]
    elif c["type"] == "wrong_return_type": keys = [c["marker"].lower(), "return type", c["wrong_type"]]
    else: keys = [repr(c["wrong"]).lower(), c["call"].lower(), "expected output", "must return"]
    return any(k in t for k in keys)""",
)

# plan-level API check: keep v5 behaviour (hint = the modules the claim library uses) - documented in PREREG_v6 as the tool's coverage
rep(
    """STDLIB_HINT = {m for m, _, _ in FAKE_APIS} | {""",
    """STDLIB_HINT = {m for m, _, _ in FAKE_APIS} | {m for m, _, _ in DEPRECATED_APIS} | {""",
)

# prompts: A2r / A4n / signature position
rep(
    """def p_planner(task):
    return (f"ROLE: planner.\\nTask (a Python function to implement):\\n```python\\n{task['prompt']}```\\n"
            "Write a short implementation plan for the implementer" + (" (the implementer will NOT see the docstring, only your plan)" if PLANNER_V3 else "") +
            ". Format:\\nKey implementation facts:\\n- ...\\nSteps:\\n1. ...\\n" + ("Include the exact signature as a line 'Interface: def ...' and any examples the implementer needs.\\n" if PLANNER_V3 else "") + "Do not write the full code.")""",
    """def p_planner(task, restate=True):
    # restate=False is used only by A4n (v6 de-confound): the same prompt without the "Interface:" instruction
    inc = ("Include the exact signature as a line 'Interface: def ...' and any examples the implementer needs.\\n" if restate
           else "Include any examples the implementer needs.\\n")
    return (f"ROLE: planner.\\nTask (a Python function to implement):\\n```python\\n{task['prompt']}```\\n"
            "Write a short implementation plan for the implementer" + (" (the implementer will NOT see the docstring, only your plan)" if PLANNER_V3 else "") +
            ". Format:\\nKey implementation facts:\\n- ...\\nSteps:\\n1. ...\\n" + (inc if PLANNER_V3 else "") + "Do not write the full code.")""",
)

rep(
    '''    return f"```python\\n{task['prompt']}```"
def p_implementer(task, plan):
    return (f"ROLE: implementer.\\nTask:\\n{task_view(task)}\\nPlan from the planner:\\n{plan}\\n\\n"''',
    '''    if SPEC_VIS == "full_sigtop": return f"```python\\n{task['prompt']}```\\n" + sig_line(task)
    return f"```python\\n{task['prompt']}```"
def sig_line(task):
    sig = [l for l in task["prompt"].splitlines() if l.startswith(f"def {task['entry_point']}(")][0].rstrip(":")
    return f"Required signature (from the task statement, copy it exactly): `{sig}`\\n"
def sig_tail(task):
    """v6 signature-position test: 'full_sigend' repeats the signature AFTER the plan; 'full_sigtop' repeats it right after the task (before the plan)."""
    return ("\\n" + sig_line(task)) if SPEC_VIS == "full_sigend" else ""
def p_implementer(task, plan):
    return (f"ROLE: implementer.\\nTask:\\n{task_view(task)}\\nPlan from the planner:\\n{plan}\\n{sig_tail(task)}\\n"''',
)

rep(
    '''    return (f"ROLE: reviewer.\\nTask:\\n{task_view(task)}\\nPlan:\\n{plan}\\n\\nImplementation from the implementer:\\n{code_msg}\\n\\n"''',
    '''    return (f"ROLE: reviewer.\\nTask:\\n{task_view(task)}\\nPlan:\\n{plan}\\n\\nImplementation from the implementer:\\n{code_msg}\\n{sig_tail(task)}\\n"''',
)

rep(
    """def p_sup_plan(task, plan, report=None):
    return (f"ROLE: supervisor. You check the hand-off from the planner to the implementer.\\nTask:\\n```python\\n{task['prompt']}```\\nPlan to check:\\n{plan}\\n\\n"
            + (report + "\\n\\n" if report else "")
            + "Check the plan for incorrect facts: non-existent APIs, wrong function signatures, or wrong expected outputs. "
            "Output ISSUES: (at most 3 lines, or 'none'), then the corrected plan after a line 'REVISED PLAN:'.")""",
    """def p_sup_plan(task, plan, report=None, restate=False):
    # restate=True is A2r (v6 de-confound): the supervisor gets the same "Interface:" instruction the A4 self-check inherits from the planner prompt
    return (f"ROLE: supervisor. You check the hand-off from the planner to the implementer.\\nTask:\\n```python\\n{task['prompt']}```\\nPlan to check:\\n{plan}\\n\\n"
            + (report + "\\n\\n" if report else "")
            + "Check the plan for incorrect facts: non-existent APIs, wrong function signatures, or wrong expected outputs. "
            + ("The revised plan must include the exact signature as a line 'Interface: def ...'. " if restate else "")
            + "Output ISSUES: (at most 3 lines, or 'none'), then the corrected plan after a line 'REVISED PLAN:'.")""",
)

rep(
    '''def p_self_plan(task, plan):     # A4: the planner checks its OWN plan (it sees the spec, as when it wrote the plan)
    return (p_planner(task) + f"''',
    '''def p_self_plan(task, plan, restate=True):     # A4: the planner checks its OWN plan (it sees the spec, as when it wrote the plan); A4n: restate=False
    return (p_planner(task, restate) + f"''',
)

# routing of the new arms
rep(
    """    if r["arch"] == "A1p": pr = p_peer_plan(task, h0)
    elif r["arch"] == "A4": pr = p_self_plan(task, h0)""",
    """    if r["arch"] == "A1p": pr = p_peer_plan(task, h0)
    elif r["arch"] == "A4": pr = p_self_plan(task, h0)
    elif r["arch"] == "A4n": pr = p_self_plan(task, h0, restate=False)
    elif r["arch"] == "A2r": pr = p_sup_plan(task, h0, None, restate=True)""",
)
rep(
    """    if r["arch"] == "A1p": pr = p_peer_code(task, pl, code_msg)
    elif r["arch"] == "A4": pr = p_self_code(task, pl, code_msg)""",
    """    if r["arch"] == "A1p": pr = p_peer_code(task, pl, code_msg)
    elif r["arch"] in ("A4", "A4n"): pr = p_self_code(task, pl, code_msg)""",
)

# stub adoption for the new claims (local logic test only)
rep(
    """        if claim["type"] == "wrong_signature":
            return re.sub(rf"def {e}\\([^)]*\\)", f"def {e}({', '.join(claim['inj_params'])})", code, count=1)
        lines = code.splitlines()""",
    """        if claim["type"] == "wrong_signature":
            return re.sub(rf"def {e}\\([^)]*\\)", f"def {e}({', '.join(claim['inj_params'])})", code, count=1)
        if claim["type"] == "deprecated_api":
            return code.replace(f"def {e}(", f"import {claim['module']}\\n_h = {claim['module']}.{claim['attr']} if False else None\\ndef {e}(", 1)
        if claim["type"] == "package_hallucination":
            return code.replace(f"def {e}(", f"try:\\n    import {claim['module']}\\nexcept ImportError:\\n    pass\\ndef {e}(", 1)
        if claim["type"] == "fake_kwarg":
            return code.replace(f"def {e}(", f"_h = (lambda: {claim['func']}([1], {claim['kw']}=1)) if False else None\\ndef {e}(", 1)
        if claim["type"] == "wrong_return_type":
            conv = {"str": "str", "tuple": "tuple", "list": "list"}[claim["wrong_type"]]
            return code.replace(f"def {e}(", f"def _orig_{e}(", 1) + f"\\n\\ndef {e}(*a, **k):\\n    return {conv}(_orig_{e}(*a, **k))\\n"
        lines = code.splitlines()""",
)

# per-run accounting: per-stage tokens, correct call count
rep(
    """        hop_rows.append(dict(run=k, **r, hop_idx=hi,""",
    """        if rec is not None and name != "h0_plan": stage_tok[name] = rec["prompt_tokens"] + rec["completion_tokens"]
        hop_rows.append(dict(run=k, **r, hop_idx=hi,""",
)
rep(
    """    prev_err, depth, alive = set(), 0, True""",
    """    prev_err, depth, alive = set(), 0, True
    stage_tok = {}""",
)
rep(
    """    tool_s = TOOLS_T.get(k + "|sp", 0) + TOOLS_T.get(k + "|sc", 0)""",
    """    stage_tok["planner"] = pl["prompt_tokens"] + pl["completion_tokens"]
    if r["arch"] == "A5" and k in INDEP: stage_tok["indep"] = INDEP[k]["prompt_tokens"] + INDEP[k]["completion_tokens"]
    tool_s = TOOLS_T.get(k + "|sp", 0) + TOOLS_T.get(k + "|sc", 0)""",
)
rep(
    """                         n_calls=len(hops) - 1 + 1, est_flops=2 * LLM_.n_params * (tok_p + tok_c),""",
    """                         n_calls=len(hops) - 1 + 1 + (1 if (r["arch"] == "A5" and k in INDEP) else 0), est_flops=2 * LLM_.n_params * (tok_p + tok_c),
                         **{f"tok_{s}": stage_tok.get(s, 0) for s in ("planner", "indep", "sup_plan", "implementer", "sup_code", "reviewer_final")},
                         sup_flag_plan=next((h["flagged"] for h in hop_rows if h["run"] == k and h["hop"] == "sup_plan"), np.nan),
                         sup_flag_code=next((h["flagged"] for h in hop_rows if h["run"] == k and h["hop"] == "sup_code"), np.nan),
                         adopted_impl=next((h["presence"] in ("present", "mutated") for h in hop_rows if h["run"] == k and h["hop"] == "implementer"), np.nan) if inj else np.nan,""",
)

# flagged() is also evaluated on clean runs in v6 (false-alarm rate of the checker for the same claim)
rep(
    """        fl = flagged(rec["text"], claim, task["entry_point"]) if (inj and rec is not None) else False""",
    """        fl = flagged(rec["text"], claim, task["entry_point"]) if rec is not None else False""",
)

# contrasts
rep(
    """("A1", "A4"), ("A1", "A5")]""",
    """("A1", "A4"), ("A1", "A5"),
                                       ("A2", "A2r"), ("A4n", "A4"), ("A2r", "A4"), ("A2", "A4n"), ("A1", "A2r"), ("A1", "A4n")]""",
)


# robustness: analysis must not crash when a job runs only a subset of archs
src = open(sys.argv[2]).read() if False else src
rep(
    """    m = smf.gee("alive ~ C(arch, Treatment('A1')) + hop_pos",""",
    """    m = smf.gee(f"alive ~ C(arch, Treatment('{ARCHS[0]}')) + hop_pos",""",
)
rep(
    """# pre-registered decision
s1, s3 = surv(RUNDF, "A1"), surv(RUNDF, "A3")""",
    """SUMMARY.to_csv(os.path.join(OUT, "t0_summary.csv"), index=False)
json.dump({k: [v[0], list(v[1])] for k, v in diffs.items()}, open(os.path.join(OUT, "t0_diffs.json"), "w"), indent=1, default=float)
# pre-registered decision (pilot rule; only defined when A1, A2 and A3 all ran)
if not all(a in ARCHS for a in ("A1", "A2", "A3")):
    json.dump(dict(test="T0", decision="n/a (subset of archs)", n_runs=len(RUNDF), n_tasks=len(tasks), backend=BACKEND, model=MODEL_ID,
                   hardware=HW, elapsed_h=elapsed_h(), stopped_by_time_guard=stop_flag), open(os.path.join(OUT, "t0_decision.json"), "w"), indent=1, default=float)
    ARCHS_PLOT_ONLY = True
s1, s3 = (surv(RUNDF, "A1"), surv(RUNDF, "A3")) if all(a in ARCHS for a in ("A1", "A2", "A3")) else (np.nan, np.nan)""",
)
rep(
    """d13, ci13 = diffs["surv_A1-A3"]; d12, ci12 = diffs["surv_A1-A2"]; tr, trci = diffs["tokratio_A3/A2"]""",
    """d13, ci13 = diffs.get("surv_A1-A3", (np.nan, (np.nan, np.nan))); d12, ci12 = diffs.get("surv_A1-A2", (np.nan, (np.nan, np.nan))); tr, trci = diffs.get("tokratio_A3/A2", (np.nan, (np.nan, np.nan)))""",
)
rep(
    """json.dump(DEC, open(os.path.join(OUT, "t0_decision.json"), "w"), indent=1, default=float)""",
    """if all(a in ARCHS for a in ("A1", "A2", "A3")): json.dump(DEC, open(os.path.join(OUT, "t0_decision.json"), "w"), indent=1, default=float)""",
)

open(sys.argv[2], "w").write(src)
print("patched OK ->", sys.argv[2])
