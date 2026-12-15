"""Prepare notebook jobs for the factorial comparison of hedging and claim location (v15f).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import os
import make_jobs as mj

HERE = mj.HERE
mj.EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v15.py"), "rb").read()
mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
Q7, C14, L8 = mj.Q7, mj.C14, mj.L8
T4 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"
F_SINGLE_TWO = "plain,hedged_suffix,fmt_assume,fmt_assume_hs,mc,mc_hs,mc_slot,mc_slot_hs"
F_LATE = "late,late_hs,late_slot,late_slot_hs"


def run(tag, model, archs, frames, conds, ntasks, seeds, budget):
    e = mj.run(tag, model, "humaneval", archs, T4, budget=budget)
    e.update(
        T0_NTASKS=str(ntasks),
        T0_SEEDS=str(seeds),
        T0_FRAMES=frames,
        T0_CONDS=conds,
        T0_NBOOT="500",
    )
    return e


def F1(m, t):
    return [run(f"f1_{t}", m, "A1,A3t,SLR", F_SINGLE_TWO, "inject", 100, 1, 5.0)]


def F2(m, t):
    return [
        run(f"f2_{t}", m, "A1,A3t,SLR", F_LATE, "inject", 100, 1, 4.0),
        run(f"cl_{t}", m, "A1,A3t,SLR", "plain", "clean", 150, 2, 3.0),
    ]


JOBS = {
    ("acct1", "t0v15f-1-q7"): F1(Q7, "q7"),
    ("acct1", "t0v15f-2-q7"): F2(Q7, "q7"),
    ("acct3", "t0v15f-1-c14"): F1(C14, "c14"),
    ("acct3", "t0v15f-2-c14"): F2(C14, "c14"),
    ("acct4", "t0v15f-1-l8"): F1(L8, "l8"),
    ("acct4", "t0v15f-2-l8"): F2(L8, "l8"),
}
if __name__ == "__main__":
    print("exp15 md5:", mj.MD5)
    for (u, slug), runs in JOBS.items():
        d, sz = mj.build(u, slug, runs)
        print(f"{u:16s} {slug:16s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
