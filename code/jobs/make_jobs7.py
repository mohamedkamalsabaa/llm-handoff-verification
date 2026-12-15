"""Prepare notebook jobs for the claim framing and independent test generation (v7).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import os
import sys
import make_jobs as mj

HERE = mj.HERE
mj.EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v7.py"), "rb").read()
mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
Q7, C14, L8 = mj.Q7, mj.C14, mj.L8
S1_TYPES = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"
S2_TYPES = "wrong_return_type,wrong_return_type,deprecated_api"


def run(tag, model, archs, ctypes, seeds, frames="plain", budget=6.0):
    e = mj.run(tag, model, "humaneval", archs, ctypes, budget=budget)
    e.update(T0_NTASKS="100", T0_SEEDS=str(seeds), T0_FRAMES=frames, T0_NBOOT="1000")
    return e


JOBS = {
    ("acct5", "t0v7-s1-q7"): [run("s1_q7", Q7, "A1,A2,A3", S1_TYPES, 2, "plain,hedged,authority")],
    ("acct1", "t0v7-s1-c14"): [
        run("s1_c14", C14, "A1,A2,A3", S1_TYPES, 2, "plain,hedged,authority")
    ],
    ("acct3", "t0v7-s2-c14"): [run("s2_c14", C14, "A1,A3,A4,A6", S2_TYPES, 3)],
    ("acct2", "t0v7-s2-l8"): [run("s2_l8", L8, "A1,A3,A4,A6", S2_TYPES, 3)],
}
if __name__ == "__main__":
    print("exp7 md5:", mj.MD5)
    for (u, slug), runs in JOBS.items():
        d, sz = mj.build(u, slug, runs)
        print(f"{u:16s} {slug:16s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
