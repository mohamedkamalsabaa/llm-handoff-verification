"""Summarize recorded outcomes for the post-review verification condition (v23)."""

import glob
import os
import sys
import json
import numpy as np
import pandas as pd

ROOT = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "v23_analysis")
os.makedirs(OUT, exist_ok=True)
CLAIMS = ["wrong_signature", "package_hallucination", "wrong_return_type"]
B = 2000


def load(prefix, tagpre):
    """Retain the job identifiers needed to pair pre- and post-review observations."""
    out = []
    for f in glob.glob(os.path.join(ROOT, f"{prefix}*", f"{tagpre}*", "t0_results", "t0_runs.csv")):
        tag = f.split(os.sep)[-3]
        p = tag.split("_")  # pc_q7_he_wrong_signature / b_q7_he_wrong_signature
        d = pd.read_csv(f)
        d["m"], d["ds"], d["claim"] = p[1], p[2], "_".join(p[3:])
        out.append(d)
    return pd.concat(out, ignore_index=True)


V = load("t0v23-", "pc_")
V = V[(V.cond == "inject") & V.arch.isin(["A2", "A3"]) & V.claim.isin(CLAIMS)]
V["cl"] = V.m + "|" + V.task_id
for c in ("final_survival", "final_survival_post", "task_pass", "task_pass_post"):
    V[c] = V[c].astype(float)
V["d_surv"] = V.final_survival - V.final_survival_post
V["d_pass"] = V.task_pass_post - V.task_pass


def boot(d, col):
    x = d.groupby("cl")[col].mean().values
    rng = np.random.default_rng(0)
    bs = x[rng.integers(0, len(x), size=(B, len(x)))].mean(1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return x.mean(), lo, hi, len(x)


rows = []
for (claim, arch), g in V.groupby(["claim", "arch"]):
    for m, gm in [("pooled", g)] + list(g.groupby("m")):
        est, lo, hi, n = boot(gm, "d_surv")
        pe, plo, phi, _ = boot(gm, "d_pass")
        rows.append(
            dict(
                claim=claim,
                arch=arch,
                model=m,
                n_clusters=n,
                runs=len(gm),
                surv_before=gm.final_survival.mean(),
                surv_after=gm.final_survival_post.mean(),
                delta=est,
                lo=lo,
                hi=hi,
                holds=bool((lo > 0 or hi < 0) and abs(est) >= 0.05),
                pass_before=gm.task_pass.mean(),
                pass_after=gm.task_pass_post.mean(),
                d_pass=pe,
                d_pass_lo=plo,
                d_pass_hi=phi,
                tok_post=gm.tok_post.mean(),
                tok_per_pp=(gm.tok_post.mean() / (est * 100)) if est > 0.001 else np.nan,
                post_flag_rate=gm.post_flagged.astype(float).mean(),
            )
        )
R = pd.DataFrame(rows)
R.to_csv(os.path.join(OUT, "v23_contrasts.csv"), index=False)
# pooled over the three claims, per arch
rows = []
for arch, g in V.groupby("arch"):
    est, lo, hi, n = boot(g.assign(cl=g.cl + "|" + g.claim), "d_surv")
    pe, plo, phi, _ = boot(g.assign(cl=g.cl + "|" + g.claim), "d_pass")
    rows.append(
        dict(
            arch=arch,
            runs=len(g),
            surv_before=g.final_survival.mean(),
            surv_after=g.final_survival_post.mean(),
            delta=est,
            lo=lo,
            hi=hi,
            d_pass=pe,
            d_pass_lo=plo,
            d_pass_hi=phi,
            tok_post=g.tok_post.mean(),
            tok_total=g.total_tokens.mean(),
        )
    )
P = pd.DataFrame(rows)
P.to_csv(os.path.join(OUT, "v23_pooled_by_arch.csv"), index=False)
# reproduction check against the balanced design (t0v16), stages 1-5 identical
S = load("t0v16-", "b_")
S = S[(S.cond == "inject") & S.arch.isin(["A2", "A3"]) & S.claim.isin(CLAIMS)]
a = V.groupby(["claim", "arch", "m"]).final_survival.mean().rename("v23")
b = (
    S.groupby(["claim", "arch", "m"]).final_survival.astype(float).mean().rename("v16")
    if False
    else S.assign(fs=S.final_survival.astype(float))
    .groupby(["claim", "arch", "m"])
    .fs.mean()
    .rename("v16")
)
REP = pd.concat([a, b], axis=1)
REP["diff_pp"] = (REP.v23 - REP.v16) * 100
REP["flag_gt5pp"] = REP.diff_pp.abs() > 5
REP.round(4).to_csv(os.path.join(OUT, "v23_reproduction_vs_v16.csv"))
print(
    "runs:",
    len(V),
    "| per claim x arch:",
    V.groupby(["claim", "arch"]).size().to_dict(),
)
print(R.round(4).to_string())
print(P.round(4).to_string())
print(REP.round(3).to_string())
json.dump(dict(n_runs=len(V), n_v16=len(S)), open(os.path.join(OUT, "v23_meta.json"), "w"))
