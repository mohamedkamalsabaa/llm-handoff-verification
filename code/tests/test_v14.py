"""Check the original v14 protocol against its historical fixtures.

These fixture-dependent checks are separate from the portable tests in tests/.
"""

import os
import sys
import json

exp, he, work = sys.argv[1:4]
os.environ.update(
    T0_STUB="1",
    T0_WORK=work,
    T0_HUMANEVAL_JSON=he,
    T0_NTASKS="12",
    T0_SEEDS="1",
    T0_SPEC_VIS="none",
    T0_NBOOT="5",
    T0_CTYPES="wrong_signature,package_hallucination,deprecated_api,wrong_return_type",
)
src = open(exp, encoding="utf-8").read().split("LLM_, BACKEND = make_backend()")[0]
g = {}
exec(compile(src, "exp14", "exec"), g)
HE, TASKS, CLAIM2, CLAIM3 = g["HE_BY_ID"], g["TASKS"], g["CLAIM2"], g["CLAIM3"]
inject, tp, split_plan, slot = g["inject"], g["text_presence"], g["split_plan"], g["to_slot_multi"]
BASE = "Key implementation facts:\n- follow the docstring\n- return a list\nSteps:\n1. implement it"

n = 0
for t in TASKS:
    tid = t["task_id"]
    task = HE[tid]
    cl = [t["claim"], CLAIM2[tid], CLAIM3[tid]]
    assert len({c["type"] for c in cl}) == 3, (
        "claim types not distinct",
        tid,
        [c["type"] for c in cl],
    )
    plan = BASE
    for c in cl:
        plan = inject(plan, c, "plain")
    for c in cl:
        assert tp(plan, c) == "present", (
            tid,
            c["type"],
            plan,
        )  # mc3: all three claims are in the plan
    sl = slot(plan, cl)
    assert sl is not None
    head, _, tail = sl.partition(
        "Assumptions (carried over from the planner, not yet confirmed against the specification):"
    )
    assert tail, ("no assumptions section", sl)
    steps_at = tail.find("Steps:")
    assump = tail[:steps_at]
    for c in cl:
        assert c["text"] in assump and c["text"] not in head, (
            "claim not (only) in the slot",
            c["type"],
            sl,
        )  # slot: claims moved out of the facts
    assert (
        "follow the docstring" in head and "return a list" in head and "Steps:" in sl
    )  # true facts and steps untouched
    # self-label prompts
    ph, ps = g["p_self_label"](task, plan, "hedge"), g["p_self_label"](task, plan, "slot")
    assert (
        "Do NOT delete or change any fact" in ph
        and "Unverified, low confidence" in ph
        and "REVISED PLAN:" in ph
    )
    assert (
        "Do NOT delete or change any fact" in ps
        and "Assumptions (not yet confirmed" in ps
        and "REVISED PLAN:" in ps
    )
    assert g["revised_plan"]("ISSUES: none\nREVISED PLAN:\n" + plan, "fallback") == plan.strip()
    n += 1
print("plan / slot / label-prompt checks ok on", n, "tasks")

# A3t: does the notes-level tool check see what the code-level check (A3) cannot?
caught_a3, caught_a3t, total = 0, 0, 0
by_type = {}
for t in TASKS:
    task, c = HE[t["task_id"]], t["claim"]
    canon = g["StubLLM"]()._canonical_code(task)
    msg = (
        "NOTES (implementer): " + c["text"] + "\n```python\n" + canon + "\n```"
    )  # the late-injection message shape
    rep_a3, _, _ = g["tool_report"](task, msg, "code")
    rep_a3t, _ = g["tool_report_notes"](task, msg, rep_a3)
    hit3 = "- no problems found" not in rep_a3
    hit3t = ("Tool report on the NOTES" in rep_a3t) and (
        "- nothing wrong found in the notes" not in rep_a3t
    )
    total += 1
    caught_a3 += hit3
    caught_a3t += hit3t
    d = by_type.setdefault(c["type"], [0, 0, 0])
    d[0] += 1
    d[1] += hit3
    d[2] += hit3t
print(f"late note flagged by the tool report: A3 {caught_a3}/{total}, A3t {caught_a3t}/{total}")
print("by claim type [n, A3 flags, A3t flags]:", by_type)
assert caught_a3 <= caught_a3t
r3 = g["p_sup_code_recheck"](
    HE[TASKS[0]["task_id"]],
    "plan",
    "NOTES: x\n```python\npass\n```",
    "Deterministic tool report:\n- none",
)
assert "Treat EVERY note as an unverified claim" in r3 and "Deterministic tool report" in r3
print("A3r prompt ok; all v14 unit checks passed")
