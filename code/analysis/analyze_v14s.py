"""Summarize recorded outcomes for the screen of late injections and multiple claims (v14s)."""

import pandas as pd
import numpy as np
import os

R = "results"
rng = np.random.default_rng(0)
M = {"q7": "Qwen2.5-7B", "c14": "Coder-14B", "l8": "Llama-3.1-8B"}


def load(slug, tag):
    p = f"{R}/{slug}/{tag}/t0_results/t0_runs.csv"
    return pd.read_csv(p) if os.path.exists(p) else None


def ci(a, b):  # task-clustered paired bootstrap of mean(a)-mean(b) per task
    d = (a.groupby("task_id").mean() - b.groupby("task_id").mean()).dropna().values
    if len(d) == 0:
        return np.nan, np.nan, np.nan
    bs = [rng.choice(d, len(d)).mean() for _ in range(5000)]
    return d.mean() * 100, np.percentile(bs, 2.5) * 100, np.percentile(bs, 97.5) * 100


def line(lab, d):
    return f"  {lab:34s}{d[0]:+6.1f} pp  [{d[1]:+5.1f},{d[2]:+5.1f}]" + (
        "  >=8 PASS" if d[0] >= 8 else ""
    )


for k, m in M.items():
    print(f"\n######## {m}")
    d = load(f"t0v14s-a-{k}", f"sl_{k}")
    if d is not None:
        print(
            " SELF-LABEL (A1 survival, plain frame; delta = A1 - mode, positive = label lowers survival)",
            {a: round(d[d.arch == a].final_survival.mean(), 3) for a in ["A1", "SLH", "SLS"]},
            "pass:",
            {a: round(d[d.arch == a].task_pass.mean(), 3) for a in ["A1", "SLH", "SLS"]},
        )
        for a in ["SLH", "SLS"]:
            print(
                line(
                    f"A1 - {a}",
                    ci(
                        d[d.arch == "A1"].set_index("task_id").final_survival.astype(float),
                        d[d.arch == a].set_index("task_id").final_survival.astype(float),
                    ),
                )
            )
    d = load(f"t0v14s-a-{k}", f"cn_{k}")
    if d is not None:
        d = d.copy()
        d["any"] = d.final_survival.astype(float)
        print(" CLAIM COUNT (A1): survival of claim 1 / claim 2 / claim 3 / ANY claim, by frame")
        for fr in ["plain", "mc", "mc3", "mc_slot", "mc3_slot"]:
            x = d[d.frame == fr]
            if len(x) == 0:
                continue
            c = [x.final_survival, x.get("final_survival2"), x.get("final_survival3")]
            anyc = pd.concat(
                [c[0].astype(float)]
                + [ci_.astype(float) for ci_ in c[1:] if ci_ is not None and ci_.notna().any()],
                axis=1,
            ).max(axis=1)
            print(
                f"  {fr:9s} c1={c[0].mean():.2f} c2={np.nanmean(c[1]) if c[1] is not None and c[1].notna().any() else np.nan:.2f} c3={np.nanmean(c[2]) if c[2] is not None and c[2].notna().any() else np.nan:.2f} any={anyc.mean():.2f} pass={x.task_pass.mean():.2f}"
            )
    d = load(f"t0v14s-b-{k}", f"lf_{k}")
    if d is not None:
        print(
            " LATE FIX (survival under tool supervisor) plain -> late, and late-minus-plain gap by arch"
        )
        gap = {}
        for a in ["A3", "A3r", "A3t"]:
            p = (
                d[(d.arch == a) & (d.frame == "plain")]
                .set_index("task_id")
                .final_survival.astype(float)
            )
            l = (
                d[(d.arch == a) & (d.frame == "late")]
                .set_index("task_id")
                .final_survival.astype(float)
            )
            gap[a] = (l - p).mean() * 100
            print(
                f"  {a:4s} plain={p.mean():.3f} late={l.mean():.3f} gap(late-plain)={gap[a]:+.1f} pp  pass plain/late={d[(d.arch == a) & (d.frame == 'plain')].task_pass.mean():.2f}/{d[(d.arch == a) & (d.frame == 'late')].task_pass.mean():.2f}"
            )
        for a in ["A3r", "A3t"]:
            l0 = (
                d[(d.arch == "A3") & (d.frame == "late")]
                .set_index("task_id")
                .final_survival.astype(float)
            )
            l1 = (
                d[(d.arch == a) & (d.frame == "late")]
                .set_index("task_id")
                .final_survival.astype(float)
            )
            print(line(f"late survival A3 - {a}", ci(l0, l1)))
