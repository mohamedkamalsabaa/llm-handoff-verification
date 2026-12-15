"""Check the original nat drift protocol against its historical fixtures.

These fixture-dependent checks are separate from the portable tests in tests/.
"""

import os
import sys
import json

exp, tasks, tpy = sys.argv[1:4]
os.environ.update(
    T0_STUB="1",
    T0_WORK="/tmp/drift_chk",
    T0_DATASET="custom",
    T0_TASKS_JSON=tasks,
    T0_TARGET_PY=tpy,
    T0_NTASKS="100",
    T0_SEEDS="1",
    T0_SPEC_VIS="none",
    T0_CTYPES="wrong_signature",
    T0_NATURAL="1",
)
src = open(exp, encoding="utf-8").read().split("LLM_, BACKEND = make_backend()")[0]
g = {}
exec(compile(src, "exp_nat", "exec"), g)
bad = []
for t in json.load(open(tasks)):
    task = g["HE_BY_ID"][t["task_id"]]
    sig = [l for l in task["prompt"].splitlines() if l.startswith(f"def {task['entry_point']}(")][0]
    canon, legacy = sig + "\n" + task["canonical_solution"], sig + "\n" + task["legacy_solution"]
    want = {"drift:" + tr["id"] for tr in task["traps"]}
    hl, hc = g["trap_hits"](task, legacy, "code"), g["trap_hits"](task, canon, "code")
    if not (hl & want):
        bad.append((t["task_id"], t["name"], "legacy trap not found in code", sorted(hl)))
    if hc:
        bad.append((t["task_id"], t["name"], "trap wrongly found in canonical code", sorted(hc)))
    plan = "Key implementation facts:\n- use this:\n```python\n" + legacy + "\n```\nSteps:\n1. done"
    if not (g["trap_hits"](task, plan, "text") & want):
        bad.append((t["task_id"], t["name"], "trap not found in plan text"))
    if g["trap_hits"](task, "Key implementation facts:\n```python\n" + canon + "\n```", "text"):
        bad.append((t["task_id"], t["name"], "trap wrongly found in canonical plan text"))
    # A3 tool check in the TARGET interpreter: flags removed module-level APIs in the legacy code, nothing in the canonical code
    ac, al = g["api_check_code"](canon), g["api_check_code"](legacy)
    if ac:
        bad.append((t["task_id"], t["name"], "tool flags canonical code", ac))
    if any(tr["kind"] in ("dotted", "module") for tr in task["traps"]) and not al:
        bad.append((t["task_id"], t["name"], "tool misses removed API in legacy code"))
    if not g["hidden_test_pass"](task, canon):
        bad.append((t["task_id"], t["name"], "canonical fails in harness"))
    if g["hidden_test_pass"](task, legacy):
        bad.append((t["task_id"], t["name"], "legacy passes in harness"))
print("drift tasks checked:", len(json.load(open(tasks))), "| problems:", len(bad))
for b in bad:
    print(" ", b)
