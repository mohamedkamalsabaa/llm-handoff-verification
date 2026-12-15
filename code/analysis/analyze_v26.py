"""Summarize recorded outcomes for the environment comparison on repeated tasks (v26)."""

import pandas as pd
import numpy as np
import glob
import sys

rng = np.random.default_rng(26)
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
        else "Llama-8B"
        if "Llama" in m
        else m
    )


def load(pat):
    fs = glob.glob(pat, recursive=True)
    d = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True) if fs else pd.DataFrame()
    if len(d):
        d["m"] = d.model.map(short)
    return d


NEWP = sys.argv[1] if len(sys.argv) > 1 else "results/t0v26-*/**/t0_results/t0_runs.csv"
new = load(NEWP)
old = load("results/t0v16-*/**/t0_results/t0_runs.csv")
CL = ["deprecated_api", "wrong_signature", "package_hallucination", "wrong_return_type"]
new = new[new.claim_type.isin(CL) & new.arch.isin(["A1", "A3"]) & (new.cond == "inject")]
old = old[old.claim_type.isin(CL) & old.arch.isin(["A1", "A3"]) & (old.cond == "inject")]
key = ["m", "dataset", "task_id", "claim_type", "arch"]
tn = new.groupby(["m", "dataset"]).task_id.nunique().to_dict()
p("new rows", len(new), "tasks per model x dataset", tn)
old = old.merge(new[["m", "dataset", "task_id"]].drop_duplicates(), on=["m", "dataset", "task_id"])
sn = new.groupby(key).final_survival.mean().astype(float).rename("new")
so = old.groupby(key).final_survival.mean().astype(float).rename("old")
j = pd.concat([sn, so], axis=1, join="inner").dropna().reset_index()
p(
    "paired cells",
    len(j),
    "old seeds per cell (median)",
    old.groupby(key).seed.nunique().median(),
    "new",
    new.groupby(key).seed.nunique().median(),
)


def bm(x, n=3000):
    x = np.asarray(x, float)
    b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return x.mean() * 100, np.percentile(b, 2.5) * 100, np.percentile(b, 97.5) * 100


def row(lbl, x):
    if len(x) == 0:
        p(f"  {lbl:34s} no data")
        return
    m, lo, hi = bm(x)
    eq = (
        "EQUIV (CI within +/-5)"
        if lo > -5 and hi < 5
        else ("DIFFERS" if lo > 0 or hi < 0 else "inconclusive")
    )
    p(f"  {lbl:34s} n={len(x):4d} diff {m:+5.1f} [{lo:+5.1f}, {hi:+5.1f}]  {eq}")


j["d"] = j.new - j.old
j["unit"] = j.m + "|" + j.dataset + "|" + j.task_id
p("\n== H0: new - old final survival (pp), pooled over models and claims, per arch")
for a in ("A1", "A3"):
    row(f"all, {a}", j[j.arch == a].groupby("unit").d.mean().values)
p("\n== per claim type")
for c in CL:
    for a in ("A1", "A3"):
        row(
            f"{c}, {a}",
            j[(j.arch == a) & (j.claim_type == c)].groupby("unit").d.mean().values,
        )
p("\n== per model")
for m in ("Qwen-7B", "Coder-14B", "Llama-8B"):
    for a in ("A1", "A3"):
        row(f"{m}, {a}", j[(j.arch == a) & (j.m == m)].groupby("unit").d.mean().values)
p("\n== levels (mean final survival %, old vs new)")
p(j.groupby(["claim_type", "arch"])[["old", "new"]].mean().mul(100).round(1).to_string())
p("\n== H1: A1-A3 contrast, new minus old")
w = j.pivot_table(index=["unit", "claim_type"], columns="arch", values=["new", "old"])
cn = w[("new", "A1")] - w[("new", "A3")]
co = w[("old", "A1")] - w[("old", "A3")]
dd = (cn - co).dropna().groupby(level=0).mean()
row("A1-A3 contrast, all claims", dd.values)
for c in CL:
    row(
        f"A1-A3 contrast, {c}",
        (cn - co).dropna().xs(c, level=1).groupby(level=0).mean().values,
    )
open("results/v26_analysis.txt", "w").write("\n".join(OUT))
print("written results/v26_analysis.txt")
