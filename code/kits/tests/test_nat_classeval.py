"""Check the original nat classeval protocol against its historical fixtures.

These fixture-dependent checks are separate from the portable tests in tests/.
"""

import os
import sys
import json
import collections

exp = sys.argv[1]
os.environ.update(
    T0_STUB="1",
    T0_WORK="/tmp/ce_chk",
    T0_DATASET="classeval",
    T0_CLASSEVAL_JSON=sys.argv[2],
    T0_NTASKS="100",
    T0_SEEDS="1",
    T0_SPEC_VIS="none",
    T0_NBOOT="5",
    T0_CTYPES="wrong_signature,package_hallucination,deprecated_api,fake_api,fake_kwarg",
)
src = open(exp, encoding="utf-8").read().split("LLM_, BACKEND = make_backend()")[0]
g = {}
exec(compile(src, "exp_nat", "exec"), g)
HE, TASKS = g["HE"], g["TASKS"]
print(
    "class tasks loaded:",
    len(HE),
    "| selected with a claim:",
    len(TASKS),
    collections.Counter(t["claim"]["type"] for t in TASKS),
)
stub = g["StubLLM"]()
fails, adopt_miss, clean_hit = [], [], []
for task in HE:
    canon = task["canonical_solution"]
    if not g["hidden_test_pass"](task, canon):
        fails.append(task["task_id"])
for t in TASKS:
    task = g["HE_BY_ID"][t["task_id"]]
    c = t["claim"]
    canon = stub._canonical_code(task)
    p0, _ = g["code_presence"](task, canon, c)
    if p0 != "absent":
        clean_hit.append((t["task_id"], c["type"], p0))
    adopted = stub._adopt(task, canon, c)
    p1, d1 = g["code_presence"](task, adopted, c)
    if p1 != "present":
        adopt_miss.append((t["task_id"], c["type"], p1, d1))
print("canonical solutions failing their own tests in the sandbox:", len(fails), fails[:20])
print("clean code wrongly detected as containing the claim:", clean_hit[:10])
print("adopted claims NOT detected:", adopt_miss[:10])
json.dump(dict(canonical_fail=fails), open("/tmp/ce_chk_fail.json", "w"))
