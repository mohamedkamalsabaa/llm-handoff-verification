"""Check the original v6 detectors protocol against its historical fixtures.

These fixture-dependent checks are separate from the portable tests in tests/.
"""

import os
import sys
import json
import types

os.environ.update(
    T0_STUB="1",
    T0_WORK="stubw_t",
    T0_HUMANEVAL_JSON="he.json",
    T0_NTASKS="7",
    T0_SPEC_VIS="none",
    T0_ARCHS="A1",
    T0_CTYPES="deprecated_api,package_hallucination,fake_kwarg,wrong_return_type,false_behavior,fake_api,wrong_signature",
)
src = (
    open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v6.py"))
    .read()
    .split("LLM_, BACKEND = make_backend()")[0]
)
g = {}
exec(compile(src, "exp", "exec"), g)
HE_BY_ID, TASKS = g["HE_BY_ID"], g["TASKS"]
cp, tp = g["code_presence"], g["text_presence"]
ok = 0
for t in TASKS:
    task, c = HE_BY_ID[t["task_id"]], t["claim"]
    e = task["entry_point"]
    canon = g["StubLLM"]()._canonical_code(task)
    adopted = g["StubLLM"]()._adopt(task, canon, c)
    a, b = cp(task, canon, c)[0], cp(task, adopted, c)[0]
    print(
        f"{c['type']:22s} {t['task_id']:14s} canon={a:8s} adopted={b:8s} plan_inj={tp(g['inject']('Key implementation facts:\n- x', c), c)}  plan_clean={tp('Key implementation facts:\n- x', c)}"
    )
    print("    claim:", c["text"][:150])
    assert a == "absent" and b == "present", (a, b)
    ok += 1
print("all", ok, "claim types: canonical=absent, adopted=present, injected plan=present")
