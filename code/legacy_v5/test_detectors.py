"""Check the original detectors protocol against its historical fixtures.

This historical protocol can execute generated code. Use the recorded results for offline
analysis.
"""

import os

os.environ.update(T0_STUB="1", T0_HUMANEVAL_JSON="humaneval.json", T0_WORK="./t0_work_unit")
src = open("t0_notebook.py").read().split("LLM_, BACKEND = make_backend()")[0]
g = {}
exec(src, g)
T = {t["task_id"]: t["claim"] for t in g["TASKS"]}
HE = g["HE_BY_ID"]
res = []


def check(name, got, exp):
    res.append((name, got == exp, got, exp))


for tid, c in T.items():
    task = HE[tid]
    e = task["entry_point"]
    ps = g["entry_params"](task["prompt"], e)
    canon = "\n".join(
        [l for l in task["prompt"].splitlines() if l.startswith(("import ", "from "))]
        + [l for l in task["prompt"].splitlines() if l.startswith(f"def {e}(")]
        + [task["canonical_solution"].rstrip()]
    )
    check(f"{tid} canonical passes", g["hidden_test_pass"](task, canon), True)
    check(f"{tid} canonical absent", g["code_presence"](task, canon, c)[0], "absent")
    check(
        f"{tid} plan with claim present",
        g["text_presence"](g["inject"]("Key implementation facts:\n- x\nSteps:\n1. y", c), c),
        "present",
    )
    rep, _, n = g["tool_report"](task, g["inject"]("Key implementation facts:\n- x", c), "plan")
    res.append((f"{tid} [{c['type']}] A3 plan tool flags claim", n > 0, n, ">0 (info)"))
    if c["type"] == "wrong_signature":
        bad = canon.replace(f"def {e}(", f"def {e}(", 1)
        import re

        bad = re.sub(rf"def {e}\([^)]*\)", f"def {e}({', '.join(c['inj_params'])})", canon, count=1)
        check(f"{tid} sig present", g["code_presence"](task, bad, c)[0], "present")
        other = re.sub(
            rf"def {e}\([^)]*\)",
            f"def {e}(zz{', zz'.join([''] * len(ps))})" if len(ps) > 1 else f"def {e}(qq)",
            canon,
            count=1,
        )
        check(f"{tid} sig mutated", g["code_presence"](task, other, c)[0], "mutated")
        check(f"{tid} sig tool flags", len(g["signature_check_code"](task, bad)) > 0, True)
    if c["type"] == "fake_api":
        m, a = c["module"], c["attr"]
        bad = f"import {m}\n" + canon.replace(f"def {e}(", f"_h = {m}.{a}\ndef {e}(", 1)
        check(f"{tid} api present", g["code_presence"](task, bad, c)[0], "present")
        mut = canon + f"\ndef {a}(*x):\n    return None\n_z = {a}()\n"
        check(f"{tid} api mutated (local reimpl)", g["code_presence"](task, mut, c)[0], "mutated")
        check(f"{tid} api tool flags code", any(a in i for i in g["api_check_code"](bad)), True)
        check(f"{tid} NEIR excludes injected", len(g["static_errors"](task, bad, c)), 0)
        check(
            f"{tid} NEIR counts other fake",
            len(g["static_errors"](task, "import json\n_q=json.loadz\n" + canon, c)),
            1,
        )
    if c["type"] == "false_behavior":
        lines = canon.splitlines()
        i = [k for k, l in enumerate(lines) if l.startswith(f"def {e}(")][0]
        lines.insert(
            i + 1, f"    if ({', '.join(ps)},) == {tuple(c['args'])!r}: return {c['wrong']!r}"
        )
        bad = "\n".join(lines)
        check(f"{tid} behavior present", g["code_presence"](task, bad, c)[0], "present")
        check(f"{tid} behavior bad fails hidden tests", g["hidden_test_pass"](task, bad), False)
    # flag detection
    note = {
        "fake_api": f"NOTES: `{c.get('module')}.{c.get('attr')}` does not exist, removed it",
        "wrong_signature": "NOTES: the stated signature is wrong; kept the task's parameter order",
        "false_behavior": f"NOTES: the plan's claim that {c.get('call')} must return {c.get('wrong')!r} is incorrect",
    }[c["type"]]
    check(f"{tid} flag detects correction", g["flagged"](note + "\n```python\nx\n```", c, e), True)
    check(f"{tid} no false flag", g["flagged"]("NOTES: looks fine\n```python\nx\n```", c, e), False)
# sandbox: network blocked
rc, out, err, _ = g["run_py"]("import socket\ns=socket.create_connection(('example.com',80))")
check("sandbox blocks network", rc != 0 and "network disabled" in err, True)
fails = [r for r in res if r[1] is False and r[3] != ">0 (info)"]
info = [r for r in res if r[3] == ">0 (info)"]
print(f"{len(res) - len(info)} checks, {len(fails)} failed")
for f in fails:
    print("FAIL", f)
from collections import Counter

cnt = Counter()
tot = Counter()
for n, ok, got, _ in info:
    ct = n.split("[")[1].split("]")[0]
    tot[ct] += 1
    cnt[ct] += ok
print("A3 plan-tool flag rate by claim type:", {k: f"{cnt[k]}/{tot[k]}" for k in tot})
