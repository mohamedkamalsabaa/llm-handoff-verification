"""Reconstruct the v24 source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OLD_POOL = """    chosen = []
    POOL_ALL = [x for x in os.environ.get("T0_POOL_ALL", "").split(",") if x]   # v16: only tasks on which EVERY listed claim type can be built -> identical task set for every claim type (balanced design)
    for t in elig:
        ct = CTYPES[len(chosen) % len(CTYPES)]
        if POOL_ALL and any(build_claim(t, x, len(chosen)) is None for x in POOL_ALL): continue
        c = build_claim(t, ct, len(chosen))
        if c is None: continue
        chosen.append(dict(task_id=t["task_id"], claim=c))
        if len(chosen) == N_TASKS: break
    return chosen"""
NEW_POOL = """    chosen = []
    POOL_ALL = [x for x in os.environ.get("T0_POOL_ALL", "").split(",") if x]   # v16: only tasks on which EVERY listed claim type can be built -> identical task set for every claim type (balanced design)
    SKIP = int(os.environ.get("T0_SKIP", 0)); k = 0     # v24: k = index of the pool-eligible task in the full stream (skipped ones count)
    for t in elig:
        ct = CTYPES[k % len(CTYPES)]
        if POOL_ALL and any(build_claim(t, x, k) is None for x in POOL_ALL): continue
        c = build_claim(t, ct, k)
        if c is None: continue
        k += 1
        if k <= SKIP: continue
        chosen.append(dict(task_id=t["task_id"], claim=c))
        if len(chosen) == N_TASKS: break
    return chosen"""
OLD_G = """    chosen = []
    for t in elig:
        ct = CTYPES[len(chosen) % len(CTYPES)]
        c = build_claim(t, ct, len(chosen))
        if c is None: continue
        chosen.append(dict(task_id=t["task_id"], claim=c))
        if len(chosen) == N_TASKS: break
    return chosen"""
NEW_G = """    chosen = []
    SKIP = int(os.environ.get("T0_SKIP", 0)); k = 0     # v24: k = index of the eligible task in the full stream (skipped ones count)
    for t in elig:
        ct = CTYPES[k % len(CTYPES)]
        c = build_claim(t, ct, k)
        if c is None: continue
        k += 1
        if k <= SKIP: continue
        chosen.append(dict(task_id=t["task_id"], claim=c))
        if len(chosen) == N_TASKS: break
    return chosen"""
for src, dst, old, new in (
    ("exp_t0v16.py", "exp_t0v24a.py", OLD_POOL, NEW_POOL),
    ("exp_t0v23.py", "exp_t0v24f.py", OLD_POOL, NEW_POOL),
    ("exp_t0v21.py", "exp_t0v24g.py", OLD_G, NEW_G),
):
    s = open(os.path.join(HERE, src)).read()
    assert s.count(old) == 1, (src, s.count(old))
    open(os.path.join(HERE, dst), "w").write(s.replace(old, new))
    print(dst, hashlib.md5(s.replace(old, new).encode()).hexdigest()[:8])
