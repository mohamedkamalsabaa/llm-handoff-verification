"""Prepare notebook jobs for the screen of late injections and multiple claims (v14s).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import os
import make_jobs as mj

HERE = mj.HERE
mj.EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v14.py"), "rb").read()
mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
Q7, C14, L8 = mj.Q7, mj.C14, mj.L8
T4 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"


def run(tag, model, archs, frames, budget):
    e = mj.run(tag, model, "humaneval", archs, T4, budget=budget)
    e.update(
        T0_NTASKS="100",
        T0_SEEDS="1",
        T0_FRAMES=frames,
        T0_CONDS="inject",
        T0_NBOOT="500",
    )
    return e


def A(m, t):
    return [
        run(f"sl_{t}", m, "A1,SLH,SLS", "plain", 2.0),
        run(f"cn_{t}", m, "A1", "plain,mc,mc3,mc_slot,mc3_slot", 2.0),
    ]


def B(m, t):
    return [run(f"lf_{t}", m, "A3,A3r,A3t", "plain,late", 3.5)]


JOBS = {
    ("acct1", "t0v14s-a-q7"): A(Q7, "q7"),
    ("acct1", "t0v14s-b-q7"): B(Q7, "q7"),
    ("acct2", "t0v14s-a-c14"): A(C14, "c14"),
    ("acct2", "t0v14s-b-c14"): B(C14, "c14"),
    ("acct3", "t0v14s-a-l8"): A(L8, "l8"),
    ("acct4", "t0v14s-b-l8"): B(L8, "l8"),
}
if __name__ == "__main__":
    print("exp14 md5:", mj.MD5)
    for (u, slug), runs in JOBS.items():
        d, sz = mj.build(u, slug, runs)
        print(f"{u:16s} {slug:16s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
