"""Prepare notebook jobs for the Qwen3-32B follow-up (v20).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import os
import json
import make_jobs as mj

HERE = mj.HERE
EXP15 = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v15.py"), "rb").read()
assert hashlib.md5(EXP15).hexdigest().startswith("019bf23f"), "exp_t0v15.py changed"
mj.EXP = EXP15
mj.MD5 = hashlib.md5(EXP15).hexdigest()
Q3_32 = "Qwen/Qwen3-32B-AWQ"
T4 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"


def run(tag, frames, budget):
    e = mj.run(tag, Q3_32, "humaneval", "A1,A3t", T4, budget=budget)
    e.update(
        T0_NTASKS="100",
        T0_SEEDS="1",
        T0_SEED_OFFSET="0",
        T0_FRAMES=frames,
        T0_CONDS="inject",
        T0_NBOOT="500",
    )
    return e


JOBS = {
    "t0v20-q32b-two": [run("q32b_two", "mc,mc_hs,mc_slot,mc_slot_hs", 4.5)],
    "t0v20-q32b-single": [run("q32b_single", "plain,hedged_suffix,fmt_assume,fmt_assume_hs", 4.0)],
    "t0v20-q32b-late": [run("q32b_late", "late,late_hs,late_slot,late_slot_hs", 4.0)],
}
if __name__ == "__main__":
    for slug, runs in JOBS.items():
        d, sz = mj.build("acct4", slug, runs)
        print(f"{slug:20s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
