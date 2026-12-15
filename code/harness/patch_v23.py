"""Reconstruct the v23 source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

import hashlib

src = open("exp_t0v16.py", encoding="utf-8").read()
a1 = 'REVIEW = run_stage("reviewer", rv_reqs) if not stop_flag else load_cache("reviewer")\n'
assert src.count(a1) == 1
stage6 = (
    a1
    + """
# Stage 6 (v23, prereg-v23): post-review check of the reviewer's FINAL code; A2 = LLM supervisor, A3 = supervisor + tool report (same as the code hand-off)
POSTCHECK = os.environ.get("T0_POSTCHECK", "0") == "1"
def p_sup_final(task, plan, code_msg, report=None):
    return (f"ROLE: supervisor. You check the reviewer's FINAL version before it is delivered.\\nTask:\\n```python\\n{task['prompt']}```\\nPlan:\\n{plan}\\n\\nFinal version to check:\\n{code_msg}\\n\\n"
            + (report + "\\n\\n" if report else "")
            + "Check the final version for incorrect facts: non-existent APIs, wrong function signatures, or wrong behaviour. "
            "Output ISSUES: (at most 3 lines, or 'none'), then the corrected complete function in one ```python block.")
def _fin0(r):
    rv = REVIEW.get(rid(r))
    if rv is None: return None
    c = extract_code(rv["text"])
    return c if c else extract_code(code_for_review(r) or "")
pf_reqs = []
if POSTCHECK and not stop_flag:
    for r in RUNS:
        if r["arch"] not in ("A2", "A3") or rid(r) not in REVIEW: continue
        task = HE_BY_ID[r["task_id"]]; msg = "```python\\n" + (_fin0(r) or "") + "\\n```"
        rep = None
        if r["arch"] == "A3":
            rep, dt, _ = tool_report(task, msg, "code"); TOOLS_T[rid(r) + "|pf"] = dt
        pf_reqs.append(dict(key=rid(r), role="sup_code", task_id=r["task_id"], arch=r["arch"], cond=r["cond"], frame=r.get("frame", "plain"), claim=CLAIM[r["task_id"]],
                            artifact=msg, prompt=p_sup_final(task, plan_for_impl(r), msg, rep), gen_seed=gseed("pf", rid(r))))
POSTF = (run_stage("sup_final", pf_reqs) if not stop_flag else load_cache("sup_final")) if pf_reqs else {}
print("post-review checks:", len(POSTF))
"""
)
src = src.replace(a1, stage6)
a2 = "hop_rows, run_rows = [], []\n"
assert src.count(a2) == 1
src = src.replace(
    a2,
    a2
    + """def post_cols(r, task, claim, inj, fc, k):
    p = POSTF.get(k)
    if p is None: return dict(post_checked=False, final_survival_post=np.nan, final_presence_post="", task_pass_post=np.nan, tok_post=0, post_flagged=np.nan, post_tool_s=0.0)
    c = extract_code(p["text"]) or fc
    pres = code_presence(task, c, claim)[0] if inj else "absent"
    return dict(post_checked=True, final_survival_post=(pres in ("present", "mutated")) if inj else np.nan, final_presence_post=pres,
                task_pass_post=hidden_test_pass(task, c), tok_post=p["prompt_tokens"] + p["completion_tokens"],
                post_flagged=flagged(p["text"], claim, task["entry_point"]), post_tool_s=TOOLS_T.get(k + "|pf", 0.0))
""",
)
a3 = "                         task_pass=hidden_test_pass(task, fc), prompt_tokens=tok_p,"
assert src.count(a3) == 1
src = src.replace(a3, "                         **post_cols(r, task, claim, inj, fc, k),\n" + a3)
open("exp_t0v23.py", "w", encoding="utf-8").write(src)
print(
    "exp_t0v23.py md5",
    hashlib.md5(src.encode()).hexdigest(),
    "base md5",
    hashlib.md5(open("exp_t0v16.py", "rb").read()).hexdigest(),
)
