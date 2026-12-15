"""Prepare notebook jobs for the specification visibility and uninstructed peer review (v29).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import json
import os
import glob
import make_jobs as mj

HERE = mj.HERE
mj.EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v29.py"), "rb").read()
mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
Q7, C14, L8 = mj.Q7, mj.C14, mj.L8
ALL7 = [
    "fake_api",
    "wrong_signature",
    "deprecated_api",
    "package_hallucination",
    "wrong_return_type",
    "fake_kwarg",
    "false_behavior",
]
C3 = ["wrong_signature", "package_hallucination", "wrong_return_type"]


def v16cache(t, d, c):
    g = glob.glob(
        os.path.join(
            os.environ.get("T0_CACHE_RESULTS", os.path.join(HERE, "results")),
            f"t0v16-{t}-{d}*",
            f"b_{t}_{d}_{c}",
            "t0_cache",
        )
    )

    if len(g) != 1:
        raise FileNotFoundError(
            f"Expected one v16 cache for {t}/{d}/{c}. Set T0_CACHE_RESULTS to a results tree containing the planner caches. Found {len(g)}."
        )
    return g[0]


def run(tag, model, ds, archs, spec, t, d, c):
    e = mj.run(tag, model, ds, archs, c, spec=spec, budget=3.0, embed_from=v16cache(t, d, c))
    e.update(
        T0_NTASKS="75",
        T0_SEEDS="1",
        T0_CONDS="inject",
        T0_NBOOT="200",
        T0_POOL_ALL=",".join(ALL7),
    )
    if model == L8:
        e["T0_MAX_NEW"] = "1536"
    return e


USERS = ["acct1", "acct2", "acct3", "acct4", "acct5", "acct6", "acct7"]
JOBS = []
i = 0
for blk, archs, spec in (("s", "A1,A2,A3", "full"), ("p", "A1,A1s,A2", "none")):
    for m, t in ((L8, "l8"), (C14, "c14"), (Q7, "q7")):
        for ds in ("humaneval", "mbpp"):
            d = "he" if ds == "humaneval" else "mb"
            JOBS.append(
                (
                    USERS[i % len(USERS)],
                    f"t0v29-{blk}-{t}-{d}",
                    [run(f"{blk}_{t}_{d}_{c}", m, ds, archs, spec, t, d, c) for c in C3],
                )
            )
            i += 1
if __name__ == "__main__":
    print("exp29 md5:", mj.MD5)
    order = []
    for u, slug, runs in JOBS:
        dd, sz = mj.build(u, slug, runs)
        order.append([slug, u])
        print(f"{u:16s} {slug:18s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
    json.dump(order, open(os.path.join(HERE, "jobs29_order.json"), "w"), indent=1)
