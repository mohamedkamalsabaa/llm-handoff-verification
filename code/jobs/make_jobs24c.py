"""Prepare notebook jobs for the MBPP tester and hedging follow-up (v24c).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import json
import os
import make_jobs as mj

HERE = mj.HERE
mj.EXP = open(
    os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v24c.py"), "rb"
).read()
mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
Q7, C14, L8 = mj.Q7, mj.C14, mj.L8
CT1 = "wrong_return_type,wrong_return_type,deprecated_api"
CT2 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"


def vrun(study, t, model):
    tag = f"{study}_{t}_mb"
    e = {
        "RUN_TAG": tag,
        "T0_MODEL": model,
        "T0_SPEC_VIS": "none",
        "T0_NBOOT": "500",
        "T0_DATASET": "mbpp",
        "T0_WORK": f"/kaggle/working/{tag}",
        "TIME_BUDGET_H": "8.0",
        "T0_SKIP": "150",
    }
    if study == "c1":
        e.update(
            T0_ARCHS="A1,A3,A4,A6",
            T0_CTYPES=CT1,
            T0_NTASKS="234",
            T0_SEEDS="3",
            T0_FRAMES="plain",
        )
    else:
        e.update(
            T0_ARCHS="A1,A2,A3",
            T0_CTYPES=CT2,
            T0_NTASKS="235",
            T0_SEEDS="2",
            T0_FRAMES="plain,hedged",
        )
    return e


# measured v8 MBPP hours at 150 tasks (c1 / c2): q7 1.89/1.25, c14 3.12/2.35, l8 3.53/2.60  -> x 1.56 for 234 tasks
USERS = ["acct2", "acct4", "acct3", "acct1", "acct5"]
if __name__ == "__main__":
    print("exp24c md5:", mj.MD5)
    order = []
    n = 0
    for study in ("c1", "c2"):
        for t, m in (("l8", L8), ("c14", C14), ("q7", Q7)):
            slug = f"t0v24c-{study}-{t}-mb"
            u = USERS[n % 5]
            n += 1
            d, sz = mj.build(u, slug, [vrun(study, t, m)])
            order.append([slug, u, 3])
            print(f"{u:16s} {slug:20s} {sz / 1e3:.0f} kB")
    p = os.path.join(HERE, "jobs24_order.json")
    prev = json.load(open(p))
    seen = {x[0] for x in order}
    json.dump([x for x in prev if x[0] not in seen] + order, open(p, "w"), indent=1)
