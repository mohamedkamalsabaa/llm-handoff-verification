"""Prepare notebook jobs for the factorial replication and Qwen3 evaluation (v19).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import os
import json
import make_jobs as mj
import make_jobs18 as m18

HERE = mj.HERE
EXP15 = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v15.py"), "rb").read()
EXP19 = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v19.py"), "rb").read()
assert hashlib.md5(EXP15).hexdigest().startswith("019bf23f"), "exp_t0v15.py changed"
Q7, C14, L8, Q3 = mj.Q7, mj.C14, mj.L8, "Qwen/Qwen3-8B"
T4 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"
F_SINGLE_TWO = "plain,hedged_suffix,fmt_assume,fmt_assume_hs,mc,mc_hs,mc_slot,mc_slot_hs"
F_LATE = "late,late_hs,late_slot,late_slot_hs"
F_COST = "plain,hedged_suffix,fmt_assume,fmt_assume_hs"


def run(tag, model, archs, frames, conds, ntasks, seeds, offset, budget):
    e = mj.run(tag, model, "humaneval", archs, T4, budget=budget)
    e.update(
        T0_NTASKS=str(ntasks),
        T0_SEEDS=str(seeds),
        T0_SEED_OFFSET=str(offset),
        T0_FRAMES=frames,
        T0_CONDS=conds,
        T0_NBOOT="500",
    )
    return e


def f1(m, t):
    return [
        run(
            f"s2f1_{t}",
            m,
            "A1,A3t,SLR",
            F_SINGLE_TWO,
            "inject",
            100,
            1,
            1,
            4.5 if t == "q7" else 7.0,
        )
    ]


def f2(m, t, b):
    return [
        run(f"s2f2_{t}", m, "A1,A3t,SLR", F_LATE, "inject", 100, 1, 1, b),
        run(f"cost_{t}", m, "A1,A3t", F_COST, "true", 150, 2, 0, b),
    ]


HE = {  # slug: runs   (insertion order = queue priority, longest first)
    "t0v19-s2f1-l8": f1(L8, "l8"),
    "t0v19-s2f1-c14": f1(C14, "c14"),
    "t0v19-q3-f1": [run("q3f1", Q3, "A1,A3t", F_SINGLE_TWO, "inject", 100, 2, 0, 5.0)],
    "t0v19-s2f1-q7": f1(Q7, "q7"),
    "t0v19-s2f2-l8": f2(L8, "l8", 4.0),
    "t0v19-s2f2-c14": f2(C14, "c14", 4.0),
    "t0v19-q3-f2": [
        run("q3f2", Q3, "A1,A3t", F_LATE, "inject", 100, 2, 0, 3.0),
        run("q3cost", Q3, "A1,A3t", F_COST, "true", 150, 2, 0, 2.0),
    ],
    "t0v19-s2f2-q7": f2(Q7, "q7", 3.0),
}
CL3 = ["package_hallucination", "wrong_signature", "deprecated_api"]


def bcb(tag, model, claim, budget):
    return m18.run(tag, model, claim, "A1,A3", "full", m18.N_TASKS, 2, "inject", budget) | dict(
        T0_FRAMES=F_COST
    )


BCB = {
    "t0v19-bcb-c14-def": [bcb(f"bd_c14_{c}", C14, c, 3.5) for c in CL3],
    "t0v19-bcb-q3-def": [bcb(f"bd_q3_{c}", Q3, c, 2.5) for c in CL3],
}
ORDER = [
    "t0v19-bcb-c14-def",
    "t0v19-s2f1-l8",
    "t0v19-s2f1-c14",
    "t0v19-q3-f1",
    "t0v19-bcb-q3-def",
    "t0v19-s2f1-q7",
    "t0v19-s2f2-l8",
    "t0v19-s2f2-c14",
    "t0v19-q3-f2",
    "t0v19-s2f2-q7",
]
if __name__ == "__main__":
    mj.EXP = EXP15
    mj.MD5 = hashlib.md5(EXP15).hexdigest()
    for slug, runs in HE.items():
        d, sz = mj.build("acct4", slug, runs)
        print(f"{slug:20s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
    mj.EXP = EXP19
    mj.MD5 = hashlib.md5(EXP19).hexdigest()
    for slug, runs in BCB.items():
        print(
            f"{slug:20s} runs={len(runs)} notebook={m18.build18('acct4', slug, runs) / 1e3:.0f} kB"
        )
    json.dump(ORDER, open(os.path.join(HERE, "jobs19_order.json"), "w"))
    print(
        "order:",
        ORDER,
        "| exp15",
        hashlib.md5(EXP15).hexdigest()[:8],
        "exp19",
        hashlib.md5(EXP19).hexdigest()[:8],
    )
