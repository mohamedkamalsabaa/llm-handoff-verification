"""Check the original v7 protocol against its historical fixtures.

These fixture-dependent checks are separate from the portable tests in tests/.
"""

import os
import json

os.environ.update(
    T0_STUB="1",
    T0_WORK="stub7t",
    T0_HUMANEVAL_JSON="he.json",
    T0_NTASKS="12",
    T0_SPEC_VIS="none",
    T0_ARCHS="A1",
    T0_NBOOT="5",
    T0_CTYPES="wrong_signature,package_hallucination,deprecated_api,wrong_return_type",
)
src = (
    open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v7.py"))
    .read()
    .split("LLM_, BACKEND = make_backend()")[0]
)
g = {}
exec(compile(src, "exp7", "exec"), g)
HE, TASKS, inject, tp, cp = (
    g["HE_BY_ID"],
    g["TASKS"],
    g["inject"],
    g["text_presence"],
    g["code_presence"],
)
n = 0
for t in TASKS:
    task, c = HE[t["task_id"]], t["claim"]
    for fr in ("plain", "hedged", "authority"):
        p = inject("Key implementation facts:\n- x\nSteps:\n1. y", c, fr)
        assert tp(p, c) == "present", (c["type"], fr, p)
        assert g["FRAME_PREFIX"][fr] in p
    canon = g["StubLLM"]()._canonical_code(task)
    adopted = g["StubLLM"]()._adopt(task, canon, c)
    # A6 execution report: the tester is the stub (asserts from the hidden tests; only to exercise the harness). Canonical must pass, wrong-type adopt must fail.
    rec = dict(
        text="```python\n"
        + "\n".join(
            f"assert {g['call_repr'](task['entry_point'], a)} == {e!r}"
            for a, e in g["parse_asserts"](task["test"])[:4]
        )
        + "\n```"
    )
    rc_, _, nc = g["exec_report"](task, canon, rec)
    ra, _, na = g["exec_report"](task, adopted, rec)
    print(f"{c['type']:22s} {t['task_id']:14s} canon_fail={nc} adopted_fail={na}")
    if c["type"] == "wrong_return_type":
        assert nc == 0 and na > 0, (nc, na, ra)
    if c["type"] != "wrong_return_type":
        assert nc == 0, rc_
    n += 1
print("ok", n)
print(rc_)
print(ra)
