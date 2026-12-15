"""Summarize recorded outcomes for the extended BigCodeBench-Hard package stratum (v27bcb)."""

import pandas as pd
import numpy as np
import glob
import sys

rng = np.random.default_rng(27)
OUT = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUT.append(s)


def short(m):
    return (
        "Qwen-7B"
        if "Qwen2.5-7B" in m
        else "Coder-14B"
        if "Coder-14B" in m
        else "Qwen3-8B"
        if "Qwen3-8B" in m
        else m
    )


def load(pat):
    fs = glob.glob(pat, recursive=True)
    if not fs:
        return pd.DataFrame()
    d = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    d["m"] = d.model.map(short)
    d = d[d.cond == "inject"]
    d["final_survival"] = d.final_survival.astype(float)
    return d


old = load("results/t0v18-bcb-[qc]*/**/t0_results/t0_runs.csv")
new = load("results/t0v27-bcb-*/**/t0_results/t0_runs.csv")


def bm(x, n=3000):
    x = np.asarray(x, float)
    if len(x) == 0:
        return (np.nan,) * 3
    b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return x.mean() * 100, np.percentile(b, 2.5) * 100, np.percentile(b, 97.5) * 100


def ind(x, y, n=3000):
    if len(x) == 0 or len(y) == 0:
        return (np.nan,) * 3
    bx = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    by = y[rng.integers(0, len(y), (n, len(y)))].mean(1)
    d = (bx - by) * 100
    return (x.mean() - y.mean()) * 100, np.percentile(d, 2.5), np.percentile(d, 97.5)


def hold(m, lo, hi):
    return "HOLDS" if (not np.isnan(m)) and abs(m) >= 5 and (lo > 0 or hi < 0) else ""


def diffs(d, a, b):
    if not len(d):
        return pd.Series(dtype=float)
    g = (
        d[d.arch.isin([a, b])]
        .groupby(["m", "task_id", "arch"])
        .final_survival.mean()
        .unstack("arch")
    )
    return (g[a] - g[b]).dropna() if a in g and b in g else pd.Series(dtype=float)


p("# BigCodeBench-Hard: v18 (79 tasks) + v27 extended-package stratum")
for nm, d in (("old", old), ("new", new)):
    if len(d):
        p(
            f"{nm}: rows {len(d)}, tasks per model {d.groupby('m').task_id.nunique().to_dict()}, seeds {d.seed.nunique()}"
        )
for c in sorted(set(old.claim_type) | set(new.claim_type if len(new) else [])):
    p(f"\n== {c}")
    for a, b in (("A1", "A2"), ("A1", "A3"), ("A1", "A4")):
        do = diffs(old[old.claim_type == c], a, b)
        dn = diffs(new[new.claim_type == c], a, b) if len(new) else pd.Series(dtype=float)
        eo, en, ea = bm(do.values), bm(dn.values), bm(pd.concat([do, dn]).values)
        s = ind(do.values, dn.values)
        p(
            f"  {a}-{b}: old {eo[0]:+5.1f} [{eo[1]:+5.1f},{eo[2]:+5.1f}] {hold(*eo):5s} | new {en[0]:+5.1f} [{en[1]:+5.1f},{en[2]:+5.1f}] n={len(dn)} {hold(*en):5s} | ALL {ea[0]:+5.1f} [{ea[1]:+5.1f},{ea[2]:+5.1f}] n={len(do) + len(dn)} {hold(*ea):5s} | old-new {s[0]:+5.1f} [{s[1]:+5.1f},{s[2]:+5.1f}]"
        )
    al = (
        pd.concat([old.assign(st="old"), new.assign(st="new")])
        if len(new)
        else old.assign(st="old")
    )
    fam = []
    for m in sorted(al.m.unique()):
        e = bm(diffs(al[(al.claim_type == c) & (al.m == m)], "A1", "A3").values)
        if hold(*e):
            fam.append(m)
    p(f"  family rule A1-A3 (all tasks): {len(fam)}/{al.m.nunique()} {fam}")
p("\nfinal survival % (A1..A4), old / new:")
for nm, d in (("old", old), ("new", new)):
    if len(d):
        p(nm)
        p(
            d.groupby(["claim_type", "arch"])
            .final_survival.mean()
            .unstack()
            .mul(100)
            .round(1)
            .to_string()
        )
open("results/v27_bcb_analysis.txt", "w").write("\n".join(OUT))
print("written results/v27_bcb_analysis.txt")
