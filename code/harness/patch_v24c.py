"""Reconstruct the v24c source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = """    chosen = []
    for t in elig:
        ct = CTYPES[len(chosen) % len(CTYPES)]
        c = build_claim(t, ct, len(chosen))
        if c is None: continue
        chosen.append(dict(task_id=t["task_id"], claim=c))
        if len(chosen) == N_TASKS: break
    return chosen"""
NEW = """    chosen = []
    SKIP = int(os.environ.get("T0_SKIP", 0)); k = 0     # v24c: k = index of the eligible task in the full stream (skipped ones count)
    for t in elig:
        ct = CTYPES[k % len(CTYPES)]
        c = build_claim(t, ct, k)
        if c is None: continue
        k += 1
        if k <= SKIP: continue
        chosen.append(dict(task_id=t["task_id"], claim=c))
        if len(chosen) == N_TASKS: break
    return chosen"""
OLDJ = 'json.dump(TASKS, open(os.path.join(OUT, "tasks_and_claims.json"), "w"), indent=1)'
NEWJ = 'json.dump(TASKS, open(os.path.join(OUT, "tasks_and_claims.json"), "w"), indent=1, default=str)   # as D3 of block A: claims can hold complex values'
s = open(os.path.join(HERE, "exp_t0v7.py")).read()
assert s.count(OLD) == 1 and s.count(OLDJ) == 1
s = s.replace(OLD, NEW).replace(OLDJ, NEWJ)
open(os.path.join(HERE, "exp_t0v24c.py"), "w").write(s)
print("exp_t0v24c.py", hashlib.md5(s.encode()).hexdigest()[:8])
