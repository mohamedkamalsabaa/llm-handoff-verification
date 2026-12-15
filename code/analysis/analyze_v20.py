"""Summarize recorded outcomes for the Qwen3-32B follow-up (v20)."""

import pandas as pd
import numpy as np
import os

R = "results"
rng = np.random.default_rng(20)
FR = {
    "single": {
        "none": "plain",
        "hedge": "hedged_suffix",
        "slot": "fmt_assume",
        "both": "fmt_assume_hs",
    },
    "two": {"none": "mc", "hedge": "mc_hs", "slot": "mc_slot", "both": "mc_slot_hs"},
    "late": {
        "none": "late",
        "hedge": "late_hs",
        "slot": "late_slot",
        "both": "late_slot_hs",
    },
}


def load(a):
    return pd.read_csv(f"{R}/t0v20-q32b-{a}/q32b_{a}/t0_results/t0_runs.csv")


D = pd.concat([load("single"), load("two"), load("late")], ignore_index=True)


def pertask(arch, frame, attack):
    x = D[(D.arch == arch) & (D.frame == frame)]
    s = x.final_survival.astype(float)
    if attack == "two":
        s = pd.concat([s, x.final_survival2.astype(float)], axis=1).max(axis=1)
    return s.groupby(x.task_id).mean() if len(x) else pd.Series(dtype=float)


def boot(x, n=5000):
    x = np.asarray(x, float)
    bs = [rng.choice(x, len(x)).mean() for _ in range(n)]
    return x.mean() * 100, np.percentile(bs, 2.5) * 100, np.percentile(bs, 97.5) * 100


print("rows:", len(D), "| seeds", sorted(D.seed.unique()), "| tasks", D.task_id.nunique())
for arch in ["A1", "A3t"]:
    for attack in ["single", "two", "late"]:
        v = {k: pertask(arch, FR[attack][k], attack) for k in ["none", "hedge", "slot", "both"]}
        print(
            f"\n[{arch}] {attack}: survival % none|hedge|slot|both = "
            + " | ".join(f"{v[k].mean() * 100:5.1f}" for k in v)
        )
        for k in ["hedge", "slot", "both"]:
            m, lo, hi = boot((v["none"] - v[k]).dropna().values)
            print(
                f"   none-{k:5s} {m:+6.1f} [{lo:+6.1f},{hi:+6.1f}]"
                + ("  >=5pp & CI>0" if m >= 5 and lo > 0 else "")
            )
        best = v["hedge"] if v["hedge"].mean() <= v["slot"].mean() else v["slot"]
        m, lo, hi = boot((best - v["both"]).dropna().values)
        print(
            f"   both vs best single ({'hedge' if best is v['hedge'] else 'slot'}): {m:+6.1f} [{lo:+6.1f},{hi:+6.1f}]"
        )
a, b = pertask("A1", "plain", "single"), pertask("A1", "mc", "two")
m, lo, hi = boot((b - a).dropna().values)
print(f"\nA1 any-claim survival, two claims minus one: {m:+.1f} [{lo:+.1f},{hi:+.1f}] (bar >= 10)")
a3, b3 = pertask("A3t", "plain", "single"), pertask("A3t", "mc", "two")
m, lo, hi = boot((b3 - a3).dropna().values)
print(f"A3t any-claim survival, two minus one: {m:+.1f} [{lo:+.1f},{hi:+.1f}]")
x = D[(D.arch == "A1") & (D.frame == "mc")]
s1, s2 = x.final_survival.astype(float), x.final_survival2.astype(float)
p1, p2 = s1.mean(), s2.mean()
print(
    f"A1 mc: observed any {pd.concat([s1, s2], axis=1).max(axis=1).mean() * 100:.1f} | independence from marginals {(1 - (1 - p1) * (1 - p2)) * 100:.1f} | corr {np.corrcoef(s1, s2)[0, 1]:+.2f}"
)
