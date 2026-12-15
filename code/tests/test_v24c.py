"""Check the original v24c protocol against its historical fixtures.

These fixture-dependent checks are separate from the portable tests in tests/.
"""

import os
import json

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "harness")
C1 = "wrong_return_type,wrong_return_type,deprecated_api"
C2 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"


def load(fn, ds, env):
    src = open(os.path.join(HERE, fn)).read()
    cut = src.index("TASKS = select_tasks()")
    for k in ("T0_SKIP", "T0_CTYPES", "T0_NTASKS"):
        os.environ.pop(k, None)
    os.environ.update(
        T0_DATASET=ds,
        T0_WORK="/tmp/w/" + ds + fn,
        T0_HUMANEVAL_JSON="/tmp/elig_data/he.json",
        T0_MBPP_JSON="/tmp/elig_data/sanitized-mbpp.json",
    )
    os.environ.update(env)
    g = {"__name__": "t"}
    exec(compile(src[:cut], fn, "exec"), g)
    return g


def key(ch):
    return [(c["task_id"], repr(c["claim"])) for c in ch]


ok = True
for name, ct in (("C1", C1), ("C2", C2)):
    for ds in ("humaneval", "mbpp"):
        env = dict(T0_CTYPES=ct, T0_NTASKS="150")
        old = key(load("exp_t0v7.py", ds, env)["select_tasks"]())
        new = key(load("exp_t0v24c.py", ds, env)["select_tasks"]())
        long = key(
            load("exp_t0v24c.py", ds, dict(T0_CTYPES=ct, T0_NTASKS="100000"))["select_tasks"]()
        )
        sk = key(
            load("exp_t0v24c.py", ds, dict(T0_CTYPES=ct, T0_NTASKS="100000", T0_SKIP="150"))[
                "select_tasks"
            ]()
        )
        c1 = old == new
        c2 = long[:150] == old
        c3 = sk == long[150:]
        ok &= c1 and c2 and c3
        print(
            f"{name} {ds}: SKIP0==v8 {c1} | long[:150]==v8 {c2} | skip150==long[150:] {c3} | v8 n={len(old)} pool={len(long)} new={len(sk)}"
        )
print("ALL OK" if ok else "FAIL")
