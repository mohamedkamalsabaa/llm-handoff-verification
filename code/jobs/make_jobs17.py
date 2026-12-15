"""Prepare notebook jobs for the Qwen2.5-32B scale check (v17).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import os
import make_jobs as mj

HERE = mj.HERE
mj.EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v16.py"), "rb").read()
mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
Q32 = "Qwen/Qwen2.5-32B-Instruct-AWQ"
ALL7 = [
    "fake_api",
    "wrong_signature",
    "deprecated_api",
    "package_hallucination",
    "wrong_return_type",
    "fake_kwarg",
    "false_behavior",
]
G = [ALL7[0:2], ALL7[2:4], ALL7[4:6], ALL7[6:7]]


def run(tag, ds, claim):
    e = mj.run(tag, Q32, ds, "A1,A2,A3,A4", claim, budget=2.5)
    e.update(
        T0_NTASKS="75",
        T0_SEEDS="1",
        T0_CONDS="inject",
        T0_NBOOT="500",
        T0_POOL_ALL=",".join(ALL7),
    )
    return e


def J(ds, grp):
    d = "he" if ds == "humaneval" else "mb"
    return [run(f"s_q32_{d}_{c}", ds, c) for c in grp]


JOBS = {
    ("acct1", "t0v17-q32-he-1"): J("humaneval", G[0]),
    ("acct1", "t0v17-q32-mb-4"): J("mbpp", G[3]),
    ("acct2", "t0v17-q32-he-2"): J("humaneval", G[1]),
    ("acct2", "t0v17-q32-mb-3"): J("mbpp", G[2]),
    ("acct3", "t0v17-q32-he-3"): J("humaneval", G[2]),
    ("acct3", "t0v17-q32-mb-2"): J("mbpp", G[1]),
    ("acct4", "t0v17-q32-he-4"): J("humaneval", G[3]),
    ("acct4", "t0v17-q32-mb-1"): J("mbpp", G[0]),
}
if __name__ == "__main__":
    print("exp16 md5:", mj.MD5)
    for (u, slug), runs in JOBS.items():
        d, sz = mj.build(u, slug, runs)
        print(f"{u:16s} {slug:16s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
