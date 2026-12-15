"""Summarize recorded outcomes for the additional tasks across study blocks (v24).

Select block A to reproduce the comparison on the additional task cohort.
"""

import pandas as pd
import numpy as np
import glob
import json
import os
import sys

R = "results"
OUT = []
rng = np.random.default_rng(24)


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUT.append(s)


def boot_mean(x, n=3000):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return (np.nan,) * 3
    b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return x.mean() * 100, np.percentile(b, 2.5) * 100, np.percentile(b, 97.5) * 100


def boot_diff_paired(a, b, n=3000):  # a, b: Series indexed by unit; paired on common units
    j = pd.concat([a, b], axis=1, join="inner").dropna()
    return boot_mean((j.iloc[:, 0] - j.iloc[:, 1]).values, n) + (len(j),)


def boot_diff_indep(x, y, n=3000):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if len(x) == 0 or len(y) == 0:
        return (np.nan,) * 3
    bx = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    by = y[rng.integers(0, len(y), (n, len(y)))].mean(1)
    d = (bx - by) * 100
    return (x.mean() - y.mean()) * 100, np.percentile(d, 2.5), np.percentile(d, 97.5)


def flag(m, lo, hi):
    return "  HOLDS" if (not np.isnan(m)) and abs(m) >= 5 and (lo > 0 or hi < 0) else ""


def short(model):
    return (
        "Qwen-7B"
        if "Qwen2.5-7B" in model
        else "Coder-14B"
        if "Coder-14B" in model
        else "Llama-8B"
        if "Llama" in model
        else model
    )


def load_new(prefix):
    fs = sorted(glob.glob(f"{R}/{prefix}-*/**/t0_results/t0_runs.csv", recursive=True))
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True) if fs else pd.DataFrame()


# block A
def block_a():
    """Compare disjoint task samples using within-task contrasts and independent wave draws."""
    p("\n################ BLOCK A: balanced design, new tasks (vLLM, 3 models) ################")
    old = pd.read_csv("../data/paper_tables/bal_min.csv")
    old = old[old.cond == "inject"].rename(columns={"m": "model", "surv": "s"})[
        ["model", "dataset", "task_id", "seed", "arch", "claim_type", "s"]
    ]
    new = load_new("t0v24a")
    if new.empty:
        p("no block A results yet")
        return
    new = new[new.cond == "inject"].copy()
    new["model"] = new.model.map(short)
    new["s"] = new.final_survival.astype(float)
    new = new[["model", "dataset", "task_id", "seed", "arch", "claim_type", "s"]]
    p("coverage (new tasks per model x dataset x claim; target HE 77 / MBPP 299; seeds per task):")
    cov = (
        new.groupby(["model", "dataset", "claim_type"])
        .agg(tasks=("task_id", "nunique"), seeds=("seed", "nunique"), runs=("s", "size"))
        .reset_index()
    )
    p(cov.to_string(index=False))
    old["src"] = "old"
    new["src"] = "new"
    both = pd.concat([old, new], ignore_index=True)

    def unit(df, arch, claim, models):
        x = df[(df.arch == arch) & (df.claim_type == claim) & (df.model.isin(models))]
        return x.groupby(["model", "task_id"]).s.mean()

    CONTR = [("A1", "A2"), ("A1", "A3"), ("A1", "A4"), ("A2", "A3"), ("A3", "A4")]
    rows = []
    for claim in sorted(both.claim_type.unique()):
        for scope, models in [("pooled", ["Qwen-7B", "Coder-14B", "Llama-8B"])] + [
            (m, [m]) for m in ["Qwen-7B", "Coder-14B", "Llama-8B"]
        ]:
            for a, b in CONTR:
                est = {}
                for name, df in (("old", old), ("new", new), ("all", both)):
                    ua, ub = unit(df, a, claim, models), unit(df, b, claim, models)
                    est[name] = boot_diff_paired(ua, ub)

                # selection check: old paired diffs vs new paired diffs (independent task sets)
                def dv(df):
                    j = pd.concat(
                        [unit(df, a, claim, models), unit(df, b, claim, models)],
                        axis=1,
                        join="inner",
                    ).dropna()
                    return (j.iloc[:, 0] - j.iloc[:, 1]).values

                sel = boot_diff_indep(dv(old), dv(new))
                rows.append(
                    dict(
                        claim=claim,
                        scope=scope,
                        contrast=f"{a}-{b}",
                        old=est["old"][0],
                        old_lo=est["old"][1],
                        old_hi=est["old"][2],
                        n_old=est["old"][3],
                        new=est["new"][0],
                        new_lo=est["new"][1],
                        new_hi=est["new"][2],
                        n_new=est["new"][3],
                        pooled=est["all"][0],
                        pooled_lo=est["all"][1],
                        pooled_hi=est["all"][2],
                        n_pooled=est["all"][3],
                        sel=sel[0],
                        sel_lo=sel[1],
                        sel_hi=sel[2],
                    )
                )
    T = pd.DataFrame(rows)
    T.to_csv(f"{R}/v24_blockA_contrasts.csv", index=False)
    p("\nA1 survival %, per claim, pooled over models: old | new | all (units = model x task):")
    for claim in sorted(both.claim_type.unique()):
        s = []
        for arch in ["A1", "A2", "A3", "A4"]:
            s.append(
                "/".join(
                    f"{unit(df, arch, claim, ['Qwen-7B', 'Coder-14B', 'Llama-8B']).mean() * 100:5.1f}"
                    for df in (old, new, both)
                )
            )
        p(f"  {claim:22s} A1 {s[0]} | A2 {s[1]} | A3 {s[2]} | A4 {s[3]}   (old/new/all)")
    p(
        "\nContrasts, pooled over models (delta pp [95% CI]; HOLDS = |delta|>=5 and CI excludes 0); selection = old minus new:"
    )
    for _, r in T[T.scope == "pooled"].iterrows():
        sel_flag = (
            "  SELECTION EFFECT"
            if (not np.isnan(r.sel)) and abs(r.sel) > 5 and (r.sel_lo > 0 or r.sel_hi < 0)
            else ""
        )
        p(
            f"  {r.claim:22s} {r.contrast}  old {r.old:+6.1f} [{r.old_lo:+6.1f},{r.old_hi:+6.1f}] n={r.n_old} | new {r.new:+6.1f} [{r.new_lo:+6.1f},{r.new_hi:+6.1f}] n={r.n_new}{flag(r.new, r.new_lo, r.new_hi)} | ALL {r.pooled:+6.1f} [{r.pooled_lo:+6.1f},{r.pooled_hi:+6.1f}] n={r.n_pooled}{flag(r.pooled, r.pooled_lo, r.pooled_hi)} | old-new {r.sel:+6.1f} [{r.sel_lo:+6.1f},{r.sel_hi:+6.1f}]{sel_flag}"
        )
    p(
        "\nSelection check within dataset (A1-A3, pooled over models; old minus new; the old set is 75 HE + 75 MBPP, the new set is mostly MBPP, so composition alone can differ):"
    )
    for ds in ["humaneval", "mbpp"]:
        for claim in sorted(both.claim_type.unique()):
            o, n_ = old[old.dataset == ds], new[new.dataset == ds]

            def dv(df):
                j = pd.concat(
                    [
                        unit(df, "A1", claim, ["Qwen-7B", "Coder-14B", "Llama-8B"]),
                        unit(df, "A3", claim, ["Qwen-7B", "Coder-14B", "Llama-8B"]),
                    ],
                    axis=1,
                    join="inner",
                ).dropna()
                return (j.iloc[:, 0] - j.iloc[:, 1]).values

            a_, b_ = dv(o), dv(n_)
            if len(a_) == 0 or len(b_) == 0:
                continue
            so = boot_diff_indep(a_, b_)
            p(
                f"  {ds:9s} {claim:22s} old {a_.mean() * 100:+6.1f} (n={len(a_)}) | new {b_.mean() * 100:+6.1f} (n={len(b_)}) | old-new {so[0]:+6.1f} [{so[1]:+6.1f},{so[2]:+6.1f}]"
                + ("  SELECTION EFFECT" if abs(so[0]) > 5 and (so[1] > 0 or so[2] < 0) else "")
            )
    p("\nFamily rule (A1-A3, all tasks): models where it HOLDS per claim:")
    for claim in sorted(both.claim_type.unique()):
        k = [
            r.scope
            for _, r in T[
                (T.claim == claim) & (T.contrast == "A1-A3") & (T.scope != "pooled")
            ].iterrows()
            if abs(r.pooled) >= 5 and (r.pooled_lo > 0 or r.pooled_hi < 0)
        ]
        p(f"  {claim:22s} {len(k)}/3 {k}")
    p("\nPrecision: SE of A1-A3 (pp, from bootstrap CI width/3.92), old vs all; MDE80 = 2.8*SE:")
    for claim in sorted(both.claim_type.unique()):
        r = T[(T.claim == claim) & (T.contrast == "A1-A3") & (T.scope == "pooled")].iloc[0]
        se_o, se_a = (r.old_hi - r.old_lo) / 3.92, (r.pooled_hi - r.pooled_lo) / 3.92
        p(
            f"  {claim:22s} SE old {se_o:4.2f} -> all {se_a:4.2f}   MDE80 old {2.8 * se_o:4.1f} -> all {2.8 * se_a:4.1f}"
        )


# block F
def block_f():
    p("\n################ BLOCK F: post-check (v23 + new tasks) ################")
    new = load_new("t0v24f")
    old = load_new("t0v23")
    if new.empty:
        p("no block F results yet")
        return
    for name, df in (
        ("old (v23)", old),
        ("new (v24f)", new),
        ("all", pd.concat([old, new], ignore_index=True)),
    ):
        p(
            f"\n{name}: survival after reviewer minus survival after post-check (pp), per claim x arch, pooled over models, unit = model x task"
        )
        df = df[df.cond == "inject"].copy()
        df["model"] = df.model.map(short)
        for claim in ["wrong_signature", "package_hallucination", "wrong_return_type"]:
            for arch in ["A2", "A3"]:
                x = df[(df.claim_type == claim) & (df.arch == arch)]
                if x.empty:
                    continue
                g = x.groupby(["model", "task_id"]).apply(
                    lambda t: pd.Series(
                        dict(
                            a=t.final_survival.astype(float).mean(),
                            b=t.final_survival_post.astype(float).mean(),
                        )
                    ),
                    include_groups=False,
                )
                m, lo, hi = boot_mean((g.a - g.b).values)
                p(
                    f"  {claim:22s} {arch}  final {g.a.mean() * 100:5.1f} -> post {g.b.mean() * 100:5.1f}   diff {m:+5.1f} [{lo:+5.1f},{hi:+5.1f}] units={len(g)}{flag(m, lo, hi)}"
                )


# block B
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
MODELS = [
    ("qwen38-27b", "Qwen3.8-27B"),
    ("gpt-oss-20b", "gpt-oss-20b"),
    ("gemma4-12b", "Gemma 4 12B"),
    ("qwen36-35b-a3b", "Qwen3.6-35B-A3B (appendix)"),
]


def pertask(D, arch, frame, attack):
    x = D[(D.arch == arch) & (D.frame == frame)]
    if x.empty:
        return pd.Series(dtype=float)
    s = x.final_survival.astype(float)
    if attack == "two":
        s = pd.concat([s, x.final_survival2.astype(float)], axis=1).max(axis=1)
    return s.groupby(x.task_id).mean()


def block_b():
    p("\n################ BLOCK B: four GGUF families, 100 new tasks x 2 seeds ################")
    for key, name in MODELS:

        def ld(prefixes):
            fs = sorted(
                f
                for pre in prefixes
                for f in glob.glob(f"{R}/{pre}-{key}-*/**/t0_results/t0_runs.csv", recursive=True)
            )
            return (
                pd.concat([pd.read_csv(f) for f in fs], ignore_index=True) if fs else pd.DataFrame()
            )

        old, new = ld(["t0v21", "t0v22"]), ld(["t0v24g"])
        p(
            f"\n==== {name}: old tasks {old.task_id.nunique() if len(old) else 0}, new tasks {new.task_id.nunique() if len(new) else 0} (seeds old {sorted(old.seed.unique()) if len(old) else []}, new {sorted(new.seed.unique()) if len(new) else []})"
        )
        if new.empty:
            p("  no new results yet")
            continue
        both = pd.concat([old, new], ignore_index=True)
        for arch in ["A1", "A3t"]:
            for attack in ["single", "two", "late"]:
                res = {}
                for nm, D in (("old", old), ("new", new), ("all", both)):
                    v = {
                        k: pertask(D, arch, FR[attack][k], attack)
                        for k in ["none", "hedge", "slot", "both"]
                    }
                    res[nm] = v
                if all(len(x) == 0 for x in res["new"].values()):
                    continue
                line = f"[{arch}] {attack:6s}"
                for nm in ("old", "new", "all"):
                    v = res[nm]
                    line += (
                        f" | {nm}: "
                        + "/".join(f"{v[k].mean() * 100:5.1f}" for k in v)
                        + f" (n={len(v['none'])})"
                    )
                p(line + "   (none/hedge/slot/both survival %)")
                for nm in ("new", "all"):
                    v = res[nm]
                    m, lo, hi, n = boot_diff_paired(v["none"], v["hedge"])
                    best = v["hedge"] if v["hedge"].mean() <= v["slot"].mean() else v["slot"]
                    m2, lo2, hi2, _ = boot_diff_paired(best, v["both"])
                    p(
                        f"     {nm:3s} H1 none-hedge {m:+6.1f} [{lo:+6.1f},{hi:+6.1f}]{flag(m, lo, hi)} | H2 best single - both {m2:+6.1f} [{lo2:+6.1f},{hi2:+6.1f}] ({'ok: both not worse (prereg H2)' if lo2 > -5 else 'both worse than best single by >= 5pp'})"
                    )
                so = boot_diff_indep(
                    (res["old"]["none"] - res["old"]["hedge"]).dropna().values,
                    (res["new"]["none"] - res["new"]["hedge"]).dropna().values,
                )
                p(
                    f"     selection check (H1 old - new): {so[0]:+6.1f} [{so[1]:+6.1f},{so[2]:+6.1f}]"
                    + ("  SELECTION EFFECT" if abs(so[0]) > 5 and (so[1] > 0 or so[2] < 0) else "")
                )
        for arch in ["A1", "A3t"]:
            a, b = (
                pertask(both, arch, "plain", "single"),
                pertask(both, arch, "mc", "two"),
            )
            m, lo, hi, n = boot_diff_paired(b, a)
            p(
                f"  H3 {arch} any-claim two minus one (all tasks): {m:+.1f} [{lo:+.1f},{hi:+.1f}] n={n}"
                + (" (bar >= 10)" if arch == "A1" else "")
            )


if __name__ == "__main__":
    w = sys.argv[1] if len(sys.argv) > 1 else "all"
    if w in ("a", "all"):
        block_a()
    if w in ("f", "all"):
        block_f()
    if w in ("b", "all"):
        block_b()
    open(f"{R}/v24_analysis.txt", "w").write("\n".join(OUT))
    print("\nwritten results/v24_analysis.txt")
