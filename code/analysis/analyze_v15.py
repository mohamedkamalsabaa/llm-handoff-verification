"""Summarize recorded outcomes for the uncertainty markers and claim placement (v15)."""

import pandas as pd
import numpy as np
import os

R = "results"
rng = np.random.default_rng(0)
M = {"q7": "Qwen2.5-7B", "c14": "Coder-14B", "l8": "Llama-3.1-8B"}


def load(slug, tag):
    p = f"{R}/{slug}/{tag}/t0_results/t0_runs.csv"
    return pd.read_csv(p) if os.path.exists(p) else None


def pc(d, a, fr=None):
    x = d[d.arch == a]
    x = x if fr is None else x[x.frame == fr]
    return x.groupby(["task_id"]).final_survival.apply(lambda s: s.astype(float).mean())


def ci(a, b):
    dd = (a - b).dropna().values
    if len(dd) == 0:
        return (np.nan,) * 3
    bs = [rng.choice(dd, len(dd)).mean() for _ in range(5000)]
    return dd.mean() * 100, np.percentile(bs, 2.5) * 100, np.percentile(bs, 97.5) * 100


def row(l, t):
    return f"  {l:30s}{t[0]:+6.1f} pp [{t[1]:+5.1f},{t[2]:+5.1f}]" + (
        "  >=5 PASS" if t[0] >= 5 and t[1] > 0 else ""
    )


print(
    "######## J1 self-label controls (survival; positive delta = lower survival than the comparator)"
)
for ds, suf in [("humaneval", "he"), ("mbpp", "mb")]:
    for k, m in M.items():
        d = load(f"t0v15-sc-{k}", f"scx_{k}_{suf}")
        if d is None:
            print(f"\n{m} {ds}: not available")
            continue
        print(f"\n{m} {ds}: n_runs={len(d)} seeds={sorted(d.seed.unique())}")
        print(
            "  survival:",
            {
                a: round(d[d.arch == a].final_survival.astype(float).mean(), 3)
                for a in ["A1", "SLC", "SLR", "SLH", "SLS"]
            },
            "| pass:",
            {
                a: round(d[d.arch == a].task_pass.mean(), 2)
                for a in ["A1", "SLC", "SLR", "SLH", "SLS"]
            },
        )
        for a, b in [("A1", "SLR"), ("SLC", "SLH"), ("SLC", "SLS"), ("A1", "SLC")]:
            print(row(f"{a} - {b}", ci(pc(d, a), pc(d, b))))
print("\n######## J2 A3 vs A3t (late frame)")
for k, m in M.items():
    d = load(f"t0v15-a3t-{k}", f"a3t_{k}")
    if d is None:
        print(f"\n{m}: not available")
        continue
    print(f"\n{m}: n_runs={len(d)} seeds={sorted(d.seed.unique())}")
    print(
        "  survival:",
        {
            f"{a}/{f}": round(
                d[(d.arch == a) & (d.frame == f)].final_survival.astype(float).mean(), 3
            )
            for a in ["A3", "A3t"]
            for f in ["plain", "late"]
        },
    )
    print(row("late A3 - A3t", ci(pc(d, "A3", "late"), pc(d, "A3t", "late"))))
