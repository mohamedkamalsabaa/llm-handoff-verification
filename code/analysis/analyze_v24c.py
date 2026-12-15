"""Summarize recorded outcomes for the MBPP tester and hedging follow-up (v24c)."""

import pandas as pd
import numpy as np
import glob

R = "results"
OUT = []
rng = np.random.default_rng(2424)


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
    fs = sorted(glob.glob(f"{R}/{pat}/**/t0_results/t0_runs.csv", recursive=True))
    d = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    d["model"] = d.model.map(short)
    return d


def bm(x, n=3000):
    """Compute percentile limits over model-task clusters after averaging seeds."""
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return (np.nan,) * 3
    b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return x.mean() * 100, np.percentile(b, 2.5) * 100, np.percentile(b, 97.5) * 100


def pdiff(a, b):
    j = pd.concat([a, b], axis=1, join="inner").dropna()
    return j.iloc[:, 0] - j.iloc[:, 1]


def ind(x, y, n=3000):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    bx = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    by = y[rng.integers(0, len(y), (n, len(y)))].mean(1)
    d = (bx - by) * 100
    return (x.mean() - y.mean()) * 100, np.percentile(d, 2.5), np.percentile(d, 97.5)


def hold(m, lo, hi):
    return "HOLDS" if abs(m) >= 5 and (lo > 0 or hi < 0) else ""


MODELS = ["Qwen-7B", "Coder-14B", "Llama-8B"]


def unit(d, models, **f):
    x = d[d.model.isin(models)]
    for k, v in f.items():
        x = x[x[k] == v] if not isinstance(v, list) else x[x[k].isin(v)]
    return x


def contrast(d, col, a, b, models, by, extra):
    """per-task paired difference col(a) - col(b); a, b = (key, value) pairs on column `by`"""
    ua = unit(d, models, **{by: a}, **extra).groupby(["model", "task_id"])[col].mean()
    ub = unit(d, models, **{by: b}, **extra).groupby(["model", "task_id"])[col].mean()
    return pdiff(ua, ub)


def report(title, old, new, col, by, a, b, extra, scopes=True):
    p(f"  {title}")
    held = []
    for scope, models in [("pooled", MODELS)] + ([(m, [m]) for m in MODELS] if scopes else []):
        do, dn = (
            contrast(old, col, a, b, models, by, extra),
            contrast(new, col, a, b, models, by, extra),
        )
        da = pd.concat([do, dn])
        eo, en, ea, s = (
            bm(do.values),
            bm(dn.values),
            bm(da.values),
            ind(do.values, dn.values),
        )
        p(
            f"    {scope:9s} old {eo[0]:+6.1f} [{eo[1]:+6.1f},{eo[2]:+6.1f}] n={len(do):4d} | new {en[0]:+6.1f} [{en[1]:+6.1f},{en[2]:+6.1f}] n={len(dn):4d} {hold(*en)} | ALL {ea[0]:+6.1f} [{ea[1]:+6.1f},{ea[2]:+6.1f}] n={len(da):4d} {hold(*ea)} | old-new {s[0]:+5.1f} [{s[1]:+5.1f},{s[2]:+5.1f}]"
        )
        if scope != "pooled" and hold(*ea):
            held.append(scope)
    p(f"    models where ALL holds: {len(held)}/3 {held}")


p(
    "################ BLOCK C: A6 and hedged framing, new MBPP tasks (prereg-v24 Addendum C) ################"
)
o1, n1 = load("t0v8-c1-*-mb"), load("t0v24c-c1-*-mb")
o2, n2 = load("t0v8-c2-*-mb"), load("t0v24c-c2-*-mb")
for nm, d in (("C1 old", o1), ("C1 new", n1), ("C2 old", o2), ("C2 new", n2)):
    p(
        f"{nm}: tasks/model "
        + str(d.groupby("model").task_id.nunique().to_dict())
        + f", seeds {sorted(d.seed.unique())}, runs {len(d)}"
    )
p("\n==== C1 (A1, A3, A4, A6; plain) ====")
I = dict(cond="inject")
p("P-C1 wrong_return_type, final_survival (pp), A3 - A6:")
report(
    "A3 - A6",
    o1,
    n1,
    "final_survival",
    "arch",
    "A3",
    "A6",
    dict(claim_type="wrong_return_type", **I),
)
p("secondary A4 - A6:")
report(
    "A4 - A6",
    o1,
    n1,
    "final_survival",
    "arch",
    "A4",
    "A6",
    dict(claim_type="wrong_return_type", **I),
)
p("secondary A1 - A6:")
report(
    "A1 - A6",
    o1,
    n1,
    "final_survival",
    "arch",
    "A1",
    "A6",
    dict(claim_type="wrong_return_type", **I),
)
p("control deprecated_api A3 - A6:")
report(
    "A3 - A6 (control)",
    o1,
    n1,
    "final_survival",
    "arch",
    "A3",
    "A6",
    dict(claim_type="deprecated_api", **I),
)
p("guard G1: clean task_pass, A6 - A3 (pp; guard fails if CI lower bound < -5 or point < -5):")
report("clean pass A6 - A3", o1, n1, "task_pass", "arch", "A6", "A3", dict(cond="clean"))
p("cost (inject, mean per run; ratio A6/A3):")
for col in ("total_tokens", "n_calls", "est_flops"):
    r = []
    for nm, d in (("old", o1), ("new", n1)):
        x = d[(d.cond == "inject")].groupby("arch")[col].mean()
        r.append(f"{nm} A3 {x['A3']:.3g} A6 {x['A6']:.3g} ratio {x['A6'] / x['A3']:.2f}")
    p(f"    {col:13s} " + " | ".join(r))
p("\n==== C2 (A1, A2, A3; plain vs hedged) ====")
for arch in ("A1", "A2", "A3"):
    lab = "P-C2 primary" if arch == "A1" else "secondary"
    p(f"{lab}: {arch} final_survival, plain - hedged (inject):")
    report(
        f"{arch} plain - hedged",
        o2,
        n2,
        "final_survival",
        "frame",
        "plain",
        "hedged",
        dict(arch=arch, cond="inject"),
    )
p("per claim type, A1 plain - hedged (all tasks pooled over models):")
for c in sorted(o2.claim_type.unique()):
    do = contrast(
        o2,
        "final_survival",
        "plain",
        "hedged",
        MODELS,
        "frame",
        dict(arch="A1", cond="inject", claim_type=c),
    )
    dn = contrast(
        n2,
        "final_survival",
        "plain",
        "hedged",
        MODELS,
        "frame",
        dict(arch="A1", cond="inject", claim_type=c),
    )
    da = pd.concat([do, dn])
    e = bm(da.values)
    p(f"    {c:22s} ALL {e[0]:+6.1f} [{e[1]:+6.1f},{e[2]:+6.1f}] n={len(da)} {hold(*e)}")
p("flag rate (supervisor flagged the claim in plan or code), inject, by framing (%):")
for arch in ("A2", "A3"):
    for nm, d in (("old", o2), ("new", n2)):
        x = d[(d.arch == arch) & (d.cond == "inject")].copy()
        x["flag"] = (
            (x.sup_flag_plan.astype(float).fillna(0) > 0)
            | (x.sup_flag_code.astype(float).fillna(0) > 0)
        ).astype(float)
        g = x.groupby("frame").flag.mean() * 100
        p(
            f"    {arch} {nm}: plain {g.get('plain', np.nan):.1f}  hedged {g.get('hedged', np.nan):.1f}"
        )
open(f"{R}/v24c_analysis.txt", "w").write("\n".join(OUT))
print("\nwritten results/v24c_analysis.txt")
