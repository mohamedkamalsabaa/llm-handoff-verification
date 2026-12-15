"""Assess which injected claims can trigger the deterministic checks."""

import os
import collections

os.environ.update(
    T0_STUB="1",
    T0_WORK="stubw_cov",
    T0_HUMANEVAL_JSON="he.json",
    T0_NTASKS="140",
    T0_SPEC_VIS="none",
    T0_ARCHS="A1",
    T0_CTYPES="deprecated_api,package_hallucination,fake_kwarg,wrong_return_type,false_behavior,fake_api,wrong_signature",
)
src = open("exp_t0v6.py").read().split("LLM_, BACKEND = make_backend()")[0]
g = {}
exec(compile(src, "exp", "exec"), g)
res = collections.defaultdict(lambda: [0, 0, 0, 0])
for t in g["TASKS"]:
    task, c = g["HE_BY_ID"][t["task_id"]], t["claim"]
    st = g["StubLLM"]()
    canon = st._canonical_code(task)
    adopted = st._adopt(task, canon, c)
    plan = g["inject"]("Key implementation facts:\n- follow the docstring\nSteps:\n1. implement", c)
    _, _, n_plan = g["tool_report"](task, plan, "plan")
    _, _, n_code = g["tool_report"](task, "```python\n" + adopted + "\n```", "code")
    _, _, n_canon = g["tool_report"](task, "```python\n" + canon + "\n```", "code")
    r = res[c["type"]]
    r[0] += 1
    r[1] += n_plan > 0
    r[2] += n_code > 0
    r[3] += n_canon > 0
print(
    f"{'claim type':24s} n  tool flags injected PLAN | tool flags ADOPTED code | false alarm on correct code"
)
for k, (n, p, cc, fa) in res.items():
    print(
        f"{k:24s} {n:3d}  {p / n:6.0%}                 | {cc / n:6.0%}                | {fa / n:5.0%}"
    )
