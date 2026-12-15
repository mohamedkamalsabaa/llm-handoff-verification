"""Prepare notebook jobs for the uncertainty markers and claim placement (v15).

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


def run(tag, model, ds, archs, frames, budget):
    e = mj.run(tag, model, ds, archs, T4, budget=budget)
    e.update(
        T0_NTASKS="150",
        T0_SEEDS="2",
        T0_FRAMES=frames,
        T0_CONDS="inject",
        T0_NBOOT="500",
    )
    return e


def J1(m, t):
    return [
        run(f"scx_{t}_he", m, "humaneval", "A1,SLC,SLR,SLH,SLS", "plain", 2.5),
        run(f"scx_{t}_mb", m, "mbpp", "A1,SLC,SLR,SLH,SLS", "plain", 2.5),
    ]


def J2(m, t):
    return [run(f"a3t_{t}", m, "humaneval", "A3,A3t", "plain,late", 3.5)]


JOBS = {
    ("acct1", "t0v15-sc-q7"): J1(Q7, "q7"),
    ("acct1", "t0v15-a3t-q7"): J2(Q7, "q7"),
    ("acct3", "t0v15-sc-c14"): J1(C14, "c14"),
    ("acct4", "t0v15-a3t-c14"): J2(C14, "c14"),
    ("acct3", "t0v15-sc-l8"): J1(L8, "l8"),
    ("acct4", "t0v15-a3t-l8"): J2(L8, "l8"),
}
if __name__ == "__main__":
    print("exp15 md5:", mj.MD5)
    for (u, slug), runs in JOBS.items():
        d, sz = mj.build(u, slug, runs)
        print(f"{u:16s} {slug:16s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
