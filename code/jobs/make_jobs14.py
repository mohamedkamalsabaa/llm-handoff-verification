"""Prepare notebook jobs for the late injections and multiple-claim messages (v14).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import os
import make_jobs as mj

HERE = mj.HERE
mj.EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v14.py"), "rb").read()
mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
T4 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"
Q3, Q32 = "Qwen/Qwen3-8B", "Qwen/Qwen2.5-32B-Instruct-AWQ"
F5 = "plain,hedged,hedge_strong,hedged_suffix,fmt_assume"  # fmt_assume = the assumptions slot


def run(tag, model, ntasks, archs, frames, conds, budget):
    e = mj.run(tag, model, "humaneval", archs, T4, budget=budget)
    e.update(
        T0_NTASKS=str(ntasks),
        T0_SEEDS="1",
        T0_SEED_OFFSET="1",
        T0_FRAMES=frames,
        T0_CONDS=conds,
        T0_NBOOT="500",
    )
    return e


# measured v12 runtimes (hours): q3 A1 0.55, A3 0.26; q32 A1 1.41, A3 0.65. Budgets below are 3x to 4x those (hard guard only).
JOBS = {
    ("acct1", "t0v14b-s2-q3"): [
        run("d_q3_s2", Q3, 150, "A1", F5, "inject,true", 2.0),
        run("d3_q3_s2", Q3, 150, "A3", "plain,hedged", "inject", 1.2),
    ],
    ("acct2", "t0v14b-s2-q32"): [
        run("d_q32_s2", Q32, 100, "A1", F5, "inject,true", 4.5),
        run("d3_q32_s2", Q32, 100, "A3", "plain,hedged", "inject", 2.5),
    ],
}
if __name__ == "__main__":
    print("exp14 md5:", mj.MD5)
    for (u, slug), runs in JOBS.items():
        d, sz = mj.build(u, slug, runs)
        print(f"{u:16s} {slug:16s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
