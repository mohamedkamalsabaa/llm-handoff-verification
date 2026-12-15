"""Prepare notebook jobs for the post-review verification condition (v23).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import json
import os
import make_jobs as mj

HERE = mj.HERE
mj.EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v23.py"), "rb").read()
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


def run(tag, model, ds, claim, budget):
    e = mj.run(tag, model, ds, "A2,A3", claim, budget=budget)
    e.update(
        T0_NTASKS="75",
        T0_SEEDS="3",
        T0_CONDS="inject",
        T0_NBOOT="200",
        T0_POOL_ALL=",".join(ALL7),
        T0_POSTCHECK="1",
    )
    if model == L8:
        e["T0_MAX_NEW"] = "1536"
    return e


JOBS = []
for m, t, u, b in (
    (L8, "l8", "acct3", 4.0),
    (C14, "c14", "acct4", 4.0),
    (Q7, "q7", "acct1", 3.0),
):
    for ds in ("humaneval", "mbpp"):
        d = "he" if ds == "humaneval" else "mb"
        JOBS.append((u, f"t0v23-{t}-{d}", [run(f"pc_{t}_{d}_{c}", m, ds, c, b) for c in C3]))
if __name__ == "__main__":
    print("exp23 md5:", mj.MD5)
    order = []
    for u, slug, runs in JOBS:
        dd, sz = mj.build(u, slug, runs)
        order.append([slug, u])
        print(f"{u:16s} {slug:16s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
    json.dump(order, open(os.path.join(HERE, "jobs23_order.json"), "w"), indent=1)
