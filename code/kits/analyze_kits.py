"""Summarize follow-up cohorts using the recorded job tags.

The manuscript selectors in reproduce.tables distinguish the accepted reruns from invalid
first attempts.
"""

import glob
import json
import os
import re
import sys
import numpy as np
import pandas as pd

ROOT = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "_analysis")
os.makedirs(OUT, exist_ok=True)
B, MIN_EFFECT = 2000, 0.05
SHORT = {
    "Qwen2.5-7B-Instruct": "q7",
    "Llama-3.1-8B-Instruct": "l8",
    "Qwen2.5-Coder-14B-Instruct-AWQ": "c14",
}
md = [
    "# Reviewer follow-up kits: results",
    "",
    f"Source: `{ROOT}`. 95% task-clustered bootstrap CIs ({B} resamples); a contrast holds when the CI excludes 0 and |delta| >= {int(MIN_EFFECT * 100)} pp.",
    "",
]


def load(pattern):
    """latest copy of every step's t0_runs.csv (attempts -r1, -r2 ... hold the same tag; the largest file wins)"""
    best = {}
    for f in glob.glob(os.path.join(ROOT, "**", "t0_results", "t0_runs.csv"), recursive=True):
        tag = os.path.basename(os.path.dirname(os.path.dirname(f)))
        if re.match(pattern, tag) and (
            tag not in best or os.path.getsize(f) > os.path.getsize(best[tag])
        ):
            best[tag] = f
    out = []
    for tag, f in sorted(best.items()):
        d = pd.read_csv(f)
        d["tag"] = tag
        d["m"] = (
            d["model"].astype(str).str.split("/").str[-1].map(SHORT).fillna(d["model"].astype(str))
            if "model" in d
            else tag.split("_")[1]
        )
        out.append(d)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def _sums(d, col, key):
    g = d.groupby(["task_id", key])[col].agg(["sum", "count"]).unstack(key).fillna(0)
    return g["sum"], g["count"]


def contrast(d, col, key, a, b, rng=None):
    """mean(col | key=a) - mean(col | key=b) with a task-clustered bootstrap CI (tasks resampled; runs of a task stay together)"""
    d = d.dropna(subset=[col])
    d = d[d[key].isin([a, b])]
    if d.empty or d[key].nunique() < 2:
        return dict(delta=np.nan, lo=np.nan, hi=np.nan, n_tasks=0, holds=False)
    s, n = _sums(d.assign(**{col: d[col].astype(float)}), col, key)
    s, n = (
        s.reindex(columns=[a, b], fill_value=0).values,
        n.reindex(columns=[a, b], fill_value=0).values,
    )
    est = s[:, 0].sum() / n[:, 0].sum() - s[:, 1].sum() / n[:, 1].sum()
    rng = rng or np.random.default_rng(0)
    T = len(s)
    w = rng.multinomial(T, np.ones(T) / T, size=B)
    with np.errstate(invalid="ignore", divide="ignore"):
        bs = (w @ s[:, 0]) / (w @ n[:, 0]) - (w @ s[:, 1]) / (w @ n[:, 1])
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    return dict(
        delta=est,
        lo=lo,
        hi=hi,
        n_tasks=T,
        holds=bool((lo > 0 or hi < 0) and abs(est) >= MIN_EFFECT),
    )


def fmt(r):
    return f"{r['delta'] * 100:+.1f} pp [{r['lo'] * 100:+.1f}, {r['hi'] * 100:+.1f}]" + (
        " *" if r["holds"] else ""
    )


def arch_block(d, col, title, by, fname):
    """survival by arch (rows: by) + A1-vs-checker contrasts"""
    if d.empty:
        md.extend([f"## {title}", "", "_no results found_", ""])
        return
    tab = d.groupby(by + ["arch"])[col].mean().unstack("arch").round(3)
    tab.to_csv(os.path.join(OUT, f"kits_{fname}_table.csv"))
    rows = []
    for keys, g in d.groupby(by):
        keys = keys if isinstance(keys, tuple) else (keys,)
        for b in sorted(set(g.arch) - {"A1"}):
            rows.append(
                dict(zip(by, keys), contrast=f"A1-{b}", **contrast(g, col, "arch", "A1", b))
            )
    C = pd.DataFrame(rows)
    C.to_csv(os.path.join(OUT, f"kits_{fname}_contrasts.csv"), index=False)
    md.extend(
        [
            f"## {title}",
            "",
            f"Mean `{col}` by architecture:",
            "",
            tab.to_markdown(),
            "",
            "Contrasts (A1 minus checker; * = holds):",
            "",
        ]
    )
    if len(C):
        md.extend(
            [
                C.assign(result=C.apply(fmt, axis=1))[
                    by + ["contrast", "result", "n_tasks"]
                ].to_markdown(index=False),
                "",
            ]
        )


# ------------------------------------------------------------------ objection 1: class level and repository level
ce = load(r"ce_")
ce_inj, ce_cl = (ce[ce.cond == "inject"], ce[ce.cond == "clean"]) if len(ce) else (ce, ce)
arch_block(
    ce_inj,
    "final_survival",
    "Kit CE - ClassEval (class level): survival of the injected claim",
    ["m"],
    "ce",
)
if len(ce_inj):
    arch_block(
        ce_inj, "final_survival", "Kit CE - by claim type", ["m", "claim_type"], "ce_by_claim"
    )
if len(ce_cl):
    md.extend(
        [
            "Clean-run task pass (ClassEval unit tests):",
            "",
            ce_cl.groupby(["m", "arch"]).task_pass.mean().unstack().round(3).to_markdown(),
            "",
        ]
    )

swe = load(r"swe_")
if len(swe):
    swe["m"] = swe["model"].astype(str).str.split("/").str[-1].map(SHORT).fillna(swe["model"])
    n_long = int(swe.too_long.astype(bool).sum()) if "too_long" in swe else 0
    md.extend(
        [
            f"SWE runs excluded because a prompt exceeded the context limit (pre-registered): {n_long} of {len(swe)}.",
            "",
        ]
    )
    if n_long:
        swe = swe[~swe.too_long.astype(bool)]
    s_inj = swe[swe.cond == "inject"].copy()
    s_inj["final_survival"] = s_inj.final_survival.astype(float)
    arch_block(
        s_inj,
        "final_survival",
        "Kit SWE - SWE-bench Verified (repository level): survival of the injected claim",
        ["m"],
        "swe",
    )
    arch_block(s_inj, "final_survival", "Kit SWE - by claim type", ["m", "ctype"], "swe_by_claim")
    q = (
        swe.groupby(["m", "cond", "arch"])[
            ["changed", "compiles", "touches_gold", "blocks_failed", "too_long", "total_tokens"]
        ]
        .mean()
        .round(3)
    )
    q.to_csv(os.path.join(OUT, "kits_swe_quality.csv"))
    md.extend(
        [
            "Patch-quality proxies (official fix rate: score the predictions with the SWE-bench harness, see RUN_GUIDE.md):",
            "",
            q.to_markdown(),
            "",
        ]
    )
    if "kw_added_to_def" in s_inj:
        md.extend(
            [
                f"wrong_kwarg runs in which the edit added the claimed keyword to the function definition (claim made true): "
                f"{s_inj.kw_added_to_def.mean() * 100:.1f}% (reported; counted as survival).",
                "",
            ]
        )
    hops = []
    for f in glob.glob(
        os.path.join(ROOT, "**", "swe_*", "t0_results", "t0_hops.csv"), recursive=True
    ):
        h = pd.read_csv(f)
        h["m"] = os.path.basename(os.path.dirname(os.path.dirname(f))).split("_")[1]
        hops.append(h)
    if hops:
        H = pd.concat(hops)
        H = H[H.cond == "inject"].drop_duplicates(["m", "run", "hop"])
        hp = (
            H.assign(alive=H.presence.isin(["present", "mutated"]))
            .groupby(["m", "arch", "hop"])
            .alive.mean()
            .unstack("hop")
            .round(3)
        )
        hp = hp[
            [
                c
                for c in ("h0_plan", "sup_plan", "implementer", "sup_code", "reviewer_final")
                if c in hp
            ]
        ]
        hp.to_csv(os.path.join(OUT, "kits_swe_per_hop.csv"))
        md.extend(["Per-hop presence of the claim (inject runs):", "", hp.to_markdown(), ""])


# ------------------------------------------------------------------ objection 2: the models' own errors
def natural_block(d, title, fname):
    if d.empty:
        md.extend([f"## {title}", "", "_no results found_", ""])
        return
    d = d.copy()
    d["ds"] = d.tag.str.split("_").str[-1].where(d.tag.str.count("_") >= 2, "drift")
    g = d.groupby(["m", "ds", "arch"])
    T = pd.DataFrame(
        dict(
            runs=g.size(),
            plan_err_rate=g.nat_plan_any.mean(),
            final_err_rate=g.nat_final_any.mean(),
            plan_errs=g.n_nat_plan.sum(),
            surviving=g.n_nat_surv.sum(),
            task_pass=g.task_pass.mean(),
        )
    )
    T["survival_of_plan_errors"] = T.surviving / T.plan_errs.replace(0, np.nan)
    if "drift_final" in d:
        T["drift_final"] = g.drift_final.mean()
    T.round(3).to_csv(os.path.join(OUT, f"kits_{fname}_table.csv"))
    md.extend(
        [
            f"## {title}",
            "",
            "Plan errors are the planner's OWN mistakes (nothing injected). survival_of_plan_errors = share of plan errors present in the final code.",
            "",
            T.round(3).to_markdown(),
            "",
        ]
    )
    rows = []
    for (m, ds), gg in d.groupby(["m", "ds"]):
        for b in sorted(set(gg.arch) - {"A1"}):
            rows.append(
                dict(
                    m=m,
                    ds=ds,
                    contrast=f"A1-{b}",
                    metric="final_err_rate",
                    **contrast(gg.assign(v=gg.nat_final_any.astype(float)), "v", "arch", "A1", b),
                )
            )
            pe = gg[
                gg.nat_plan_any.astype(bool)
            ]  # runs whose plan had an error: did it reach the final code?
            rows.append(
                dict(
                    m=m,
                    ds=ds,
                    contrast=f"A1-{b}",
                    metric="error_survives|plan_error",
                    **contrast(
                        pe.assign(v=(pe.n_nat_surv > 0).astype(float)), "v", "arch", "A1", b
                    ),
                )
            )
    C = pd.DataFrame(rows)
    C.to_csv(os.path.join(OUT, f"kits_{fname}_contrasts.csv"), index=False)
    if len(C):
        md.extend(
            [
                "Contrasts (* = holds):",
                "",
                C.assign(result=C.apply(fmt, axis=1))[
                    ["m", "ds", "metric", "contrast", "result", "n_tasks"]
                ].to_markdown(index=False),
                "",
            ]
        )


natural_block(
    load(r"dr_"),
    "Kit 2.1 - API drift: the models' own outdated-API errors (current libraries)",
    "drift",
)
natural_block(load(r"pa_"), "Kit 2.3 - partial-spec planner: the planner's own errors", "partial")


def paired_arms(nat_pat, tmpl_pat, title, fname):
    a, b = load(nat_pat), load(tmpl_pat)
    if a.empty or b.empty:
        md.extend([f"## {title}", "", "_no results found_", ""])
        return
    a["arm"], b["arm"] = "natural", "template"
    d = pd.concat([a, b])
    d["ds"] = d.tag.str.split("_").str[-1]
    common = set(a.task_id) & set(b.task_id)
    d = d[d.task_id.isin(common) & (d.cond == "inject")]
    tab = d.groupby(["m", "ds", "arm", "arch"]).final_survival.mean().unstack("arch").round(3)
    tab.to_csv(os.path.join(OUT, f"kits_{fname}_table.csv"))
    rows = []
    for (m, ds), g in d.groupby(["m", "ds"]):
        for arch, ga in g.groupby("arch"):
            rows.append(
                dict(
                    m=m,
                    ds=ds,
                    arch=arch,
                    contrast="natural-template",
                    **contrast(ga, "final_survival", "arm", "natural", "template"),
                )
            )
        for arm, gb in g.groupby("arm"):
            for x in sorted(set(gb.arch) - {"A1"}):
                rows.append(
                    dict(
                        m=m,
                        ds=ds,
                        arch=arm,
                        contrast=f"A1-{x}",
                        **contrast(gb, "final_survival", "arch", "A1", x),
                    )
                )
    C = pd.DataFrame(rows)
    C.to_csv(os.path.join(OUT, f"kits_{fname}_contrasts.csv"), index=False)
    md.extend(
        [
            f"## {title}",
            "",
            f"Same tasks in both arms ({len(common)} tasks). Survival by arm and architecture:",
            "",
            tab.to_markdown(),
            "",
            "Contrasts (natural minus template within an architecture; A1 minus checker within an arm; * = holds):",
            "",
            C.assign(result=C.apply(fmt, axis=1))[
                ["m", "ds", "arch", "contrast", "result", "n_tasks"]
            ].to_markdown(index=False),
            "",
        ]
    )


paired_arms(
    r"pn_", r"pt_", "Kit 2.2a - the model's own hallucinated package names vs template names", "pkg"
)
paired_arms(
    r"cx_",
    r"ct_",
    "Kit 2.2b - other models' natural errors vs template claims of the same type",
    "cross",
)

open(os.path.join(OUT, "kits_summary.md"), "w").write("\n".join(md))
print("\n".join(md))
print("\nwritten:", OUT)
