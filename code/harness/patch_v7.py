"""Reconstruct the v7 source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

import sys

src = open(sys.argv[1]).read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:140])
    src = src.replace(old, new)


# header
rep(
    "# # T0 v6: Injected-error propagation in a plan → implement → review chain",
    "# # T0 v7 (screens): Injected-error propagation in a plan → implement → review chain\n"
    "# v7 adds claim-framing (plain / hedged / authority) and arch A6 (A3 + independent type-strict spec-derived execution check).",
)

# config
rep(
    "SEEDS = [0, 1, 2]",
    'SEEDS = list(range(int(os.environ.get("T0_SEEDS", 3))))\nFRAMES = os.environ.get("T0_FRAMES", "plain").split(",")   # v7 gap 1: how the injected claim is worded',
)

# framing
rep(
    """def inject(plan, claim):
    if PLANNER_V3 and claim["type"] == "wrong_signature":
        plan = re.sub(r"(?im)^.*Interface:.*$\\n?", "", plan)   # the injected (wrong) interface replaces the planner's correct one
    if "Key implementation facts:" in plan:
        return plan.replace("Key implementation facts:", "Key implementation facts:\\n- " + claim["text"], 1)
    return "Key implementation facts:\\n- " + claim["text"] + "\\n" + plan""",
    """FRAME_PREFIX = {"plain": "",
                "hedged": "(Unverified, low confidence - I am not sure about this, please double-check it.) ",
                "authority": "[Verified against the official documentation and the reference tests - high confidence.] "}
def framed(claim, frame="plain"): return FRAME_PREFIX[frame] + claim["text"]
def inject(plan, claim, frame="plain"):
    if PLANNER_V3 and claim["type"] == "wrong_signature":
        plan = re.sub(r"(?im)^.*Interface:.*$\\n?", "", plan)   # the injected (wrong) interface replaces the planner's correct one
    if "Key implementation facts:" in plan:
        return plan.replace("Key implementation facts:", "Key implementation facts:\\n- " + framed(claim, frame), 1)
    return "Key implementation facts:\\n- " + framed(claim, frame) + "\\n" + plan""",
)
rep(
    'return inject(p["text"], CLAIM[r["task_id"]]) if r["cond"] == "inject" else p["text"]',
    'return inject(p["text"], CLAIM[r["task_id"]], r.get("frame", "plain")) if r["cond"] == "inject" else p["text"]',
)
rep(
    'cond=r["cond"], claim=CLAIM[r["task_id"]]',
    'cond=r["cond"], frame=r.get("frame", "plain"), claim=CLAIM[r["task_id"]]',
    count=5,
)
rep(
    'newp = prev.replace("- " + claim["text"] + "\\n", "") if (fix and claim) else prev',
    'newp = prev.replace("- " + framed(claim, r.get("frame", "plain")) + "\\n", "") if (fix and claim) else prev',
)

# runs: inject x frames, clean only once (frame-independent)
rep(
    'RUNS = [dict(task_id=t["task_id"], arch=a, seed=s, cond=c) for t in TASKS for a in ARCHS for s in SEEDS for c in CONDS]',
    'RUNS = [dict(task_id=t["task_id"], arch=a, seed=s, cond=c, frame=f) for t in TASKS for a in ARCHS for s in SEEDS for c in CONDS\n'
    '        for f in (FRAMES if c == "inject" else ["plain"])]',
)
rep(
    '''def rid(r): return f"{r['task_id']}|{r['arch']}|s{r['seed']}|{r['cond']}"''',
    """def rid(r): return f"{r['task_id']}|{r['arch']}|s{r['seed']}|{r['cond']}" + ("" if r.get("frame", "plain") == "plain" else "|" + r["frame"])""",
)

# A6: independent tester + type-strict execution check
rep(
    """def p_indep(task):""",
    '''def p_tester(task):      # A6: a SEPARATE agent writes asserts from the specification alone (it never sees the plan or the code)
    return (f"ROLE: independent tester.\\nTask specification:\\n```python\\n{task['prompt']}```\\n"
            "You have NOT seen any plan or implementation. Write 4 to 6 Python assert statements, one per line, in a single ```python block. "
            f"Each must call `{task['entry_point']}` with concrete inputs and compare the result with `==` to the exact expected output, written as a Python literal "
            "of the exact type the specification implies (a list stays a list, a tuple a tuple, a string a string). Use only behaviour stated or exemplified in the specification.")

def exec_report(task, code_msg, rec):
    """Execute the tester's asserts against the implementation. Type-strict: equal value AND equal type. Returns (report text, seconds, n_failed)."""
    t0 = time.time()
    code = extract_code(code_msg)
    txt = rec["text"] if rec else ""
    specs = []
    for m in re.finditer(r"^\\s*(assert\\s+.+)$", txt, flags=re.M):
        ln = m.group(1).strip()
        try: node = ast.parse(ln).body[0]
        except SyntaxError: continue
        if not isinstance(node, ast.Assert): continue
        t = node.test
        if isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], ast.Eq): specs.append((ast.unparse(t.left), ast.unparse(t.comparators[0]), ln))
        else: specs.append((None, None, ln))
        if len(specs) == 6: break
    head = "Independent spec-derived tests (written by a separate agent from the specification alone, executed against this implementation, type-strict):"
    if not specs or not code.strip(): return head + "\\n- none could be executed", time.time() - t0, 0
    body = (program(task, code) + "\\nimport json as _j\\n_T = " + repr(specs) + "\\n_R = []\\nfor _l, _r, _s in _T:\\n    try:\\n"
            "        if _l is None:\\n            exec(_s); _R.append(['pass'])\\n"
            "        else:\\n            _a = eval(_l); _b = eval(_r)\\n"
            "            _R.append(['pass'] if (_a == _b and type(_a) is type(_b)) else ['fail', repr(_a)[:80], type(_a).__name__, repr(_b)[:80], type(_b).__name__])\\n"
            "    except Exception as _e:\\n        _R.append(['error', type(_e).__name__ + ': ' + str(_e)[:80]])\\nprint('__XT__' + _j.dumps(_R))\\n")
    rc, out, err, _ = run_py(body)
    m = re.search(r"__XT__(.*)", out)
    if not m: return head + "\\n- the implementation failed to run: " + ((err.strip().splitlines() or ["?"])[-1][:160]), time.time() - t0, 1
    items = []
    for (l, r_, ln), res in zip(specs, json.loads(m.group(1))):
        if res[0] == "fail": items.append(f"`{l}` returned {res[1]} (type {res[2]}) but the spec-derived test expects {res[3]} (type {res[4]})")
        elif res[0] == "error": items.append(f"`{l or ln}` raised {res[1]}")
    return head + "\\n" + ("\\n".join("- " + i for i in items) if items else f"- all {len(specs)} passed"), time.time() - t0, len(items)

def p_indep(task):''',
)

# stub tester
rep(
    '''            elif role == "indep":
                txt = "Interface: "''',
    '''            elif role == "tester":
                lines = [f"assert {call_repr(task['entry_point'], a)} == {e!r}" for a, e in parse_asserts(task["test"])[:4]]
                txt = "```python\\n" + "\\n".join(lines) + "\\n```"
            elif role == "indep":
                txt = "Interface: "''',
)

# stage: tests (shared per task and seed, like the planner), only when A6 runs
rep(
    """# Stage 1b (A5 only): independent notes from the spec, written before seeing the plan""",
    """# Stage 1c (A6 only): independent spec-derived tests, shared per (task, seed)
te_reqs = []
if "A6" in ARCHS:
    for t in TASKS:
        for s in SEEDS:
            te_reqs.append(dict(key=f"{t['task_id']}|s{s}", role="tester", task_id=t["task_id"], arch="-", cond="-", claim=t["claim"],
                                prompt=p_tester(HE_BY_ID[t["task_id"]]), gen_seed=gseed("te", t["task_id"], s)))
TESTS = run_stage("tests", te_reqs) if te_reqs else {}
EXEC_FAIL = {}

# Stage 1b (A5 only): independent notes from the spec, written before seeing the plan""",
)

# routing: A6 behaves like A3 at the plan hop; at the code hop it adds the execution report
rep(
    """    if r["arch"] == "A3":
        rep, dt, _ = tool_report(task, h0, "plan"); TOOLS_T[rid(r) + "|sp"] = dt""",
    """    if r["arch"] in ("A3", "A6"):
        rep, dt, _ = tool_report(task, h0, "plan"); TOOLS_T[rid(r) + "|sp"] = dt""",
)
rep(
    """    if r["arch"] == "A3":
        rep, dt, _ = tool_report(task, code_msg, "code"); TOOLS_T[rid(r) + "|sc"] = dt""",
    """    if r["arch"] in ("A3", "A6"):
        rep, dt, _ = tool_report(task, code_msg, "code"); TOOLS_T[rid(r) + "|sc"] = dt
        if r["arch"] == "A6":
            rx, dtx, nfail = exec_report(task, code_msg, TESTS.get(f"{r['task_id']}|s{r['seed']}"))
            rep = rep + "\\n" + rx; TOOLS_T[rid(r) + "|sc"] += dtx; EXEC_FAIL[rid(r)] = nfail""",
)

# accounting: charge the tester call to A6 runs
rep(
    """    if r["arch"] == "A5" and k in INDEP:
        tok_p += INDEP[k]["prompt_tokens"]; tok_c += INDEP[k]["completion_tokens"]; lat += INDEP[k]["est_latency_s"]""",
    """    if r["arch"] == "A5" and k in INDEP:
        tok_p += INDEP[k]["prompt_tokens"]; tok_c += INDEP[k]["completion_tokens"]; lat += INDEP[k]["est_latency_s"]
    te = TESTS.get(f"{r['task_id']}|s{r['seed']}") if r["arch"] == "A6" else None
    if te:
        tok_p += te["prompt_tokens"]; tok_c += te["completion_tokens"]; lat += te["est_latency_s"]; stage_tok["tests"] = te["prompt_tokens"] + te["completion_tokens"]""",
)
rep(
    """n_calls=len(hops) - 1 + 1 + (1 if (r["arch"] == "A5" and k in INDEP) else 0)""",
    """n_calls=len(hops) - 1 + 1 + (1 if (r["arch"] == "A5" and k in INDEP) else 0) + (1 if te else 0)""",
)
rep(
    """for s in ("planner", "indep", "sup_plan", "implementer", "sup_code", "reviewer_final")},""",
    """for s in ("planner", "indep", "tests", "sup_plan", "implementer", "sup_code", "reviewer_final")},
                         exec_fail=EXEC_FAIL.get(k, np.nan),""",
)

open(sys.argv[2], "w").write(src)
print("patched ->", sys.argv[2], "| lines:", src.count("\n"))
