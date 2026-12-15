"""Check the original v24 protocol against its historical fixtures.

These fixture-dependent checks are separate from the portable tests in tests/.
"""

import os
import sys
import json

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "harness")
ALL7 = "fake_api,wrong_signature,deprecated_api,package_hallucination,wrong_return_type,fake_kwarg,false_behavior"


def load(fn, ds, env):
    src = open(os.path.join(HERE, fn)).read()
    cut = src.index("TASKS = select_tasks()")
    os.environ.update(
        T0_DATASET=ds,
        T0_WORK="/tmp/w/" + ds + fn,
        T0_HUMANEVAL_JSON="/tmp/elig_data/he.json",
        T0_MBPP_JSON="/tmp/elig_data/sanitized-mbpp.json",
    )
    for k in ("T0_SKIP", "T0_POOL_ALL", "T0_CTYPES", "T0_NTASKS"):
        os.environ.pop(k, None)
    os.environ.update(env)
    g = {"__name__": "t"}
    exec(compile(src[:cut], fn, "exec"), g)
    return g


def key(ch):
    return [(c["task_id"], json.dumps(c["claim"], sort_keys=True, default=str)) for c in ch]


ok = True
for ds in ("humaneval", "mbpp"):
    env = dict(T0_POOL_ALL=ALL7, T0_NTASKS="75")
    old = key(load("exp_t0v16.py", ds, env)["select_tasks"]())
    new = key(load("exp_t0v24a.py", ds, env)["select_tasks"]())
    long = key(
        load("exp_t0v24a.py", ds, dict(T0_POOL_ALL=ALL7, T0_NTASKS="100000"))["select_tasks"]()
    )
    sk = key(
        load("exp_t0v24a.py", ds, dict(T0_POOL_ALL=ALL7, T0_NTASKS="100000", T0_SKIP="75"))[
            "select_tasks"
        ]()
    )
    c1 = old == new
    c2 = long[:75] == old
    c3 = sk == long[75:]
    ok &= c1 and c2 and c3
    print(
        f"{ds}: SKIP0==old {c1} | long[:75]==old {c2} | skip75==long[75:] {c3} | pool {len(long)} new after 75: {len(sk)}"
    )
# GGUF harness (no POOL_ALL, 4 claim types, as v21)
T4 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"
for ds in ("humaneval", "mbpp"):
    env = dict(T0_CTYPES=T4, T0_NTASKS="100")
    old = key(load("exp_t0v21.py", ds, env)["select_tasks"]())
    new = key(load("exp_t0v24g.py", ds, env)["select_tasks"]())
    long = key(load("exp_t0v24g.py", ds, dict(T0_CTYPES=T4, T0_NTASKS="100000"))["select_tasks"]())
    sk = key(
        load("exp_t0v24g.py", ds, dict(T0_CTYPES=T4, T0_NTASKS="100000", T0_SKIP="100"))[
            "select_tasks"
        ]()
    )
    c1 = old == new
    c3 = sk == long[100:] if ds == "humaneval" else True
    ok &= c1 and (long[:100] == old if ds == "humaneval" else True) and c3
    print(
        f"gguf {ds}: new==old {c1} | long[:100]==old {long[:100] == old} | skip100==long[100:] {sk == long[100:]} | pool {len(long)} remaining after first 100: {len(long) - 100}"
    )
print("ALL OK" if ok else "FAIL")
