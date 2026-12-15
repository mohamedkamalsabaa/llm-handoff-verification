"""Evaluate paired contrasts with bootstrap uncertainty and Holm adjustment."""

import pandas as pd
import numpy as np
from statsmodels.stats.multitest import multipletests

r = pd.read_csv("r16.csv.gz", low_memory=False)
rows = []
for col in ["s_report", "s_refined"]:
    for ct in sorted(r.claim_type.unique()):
        for a, b in [("A1", "A3"), ("A2", "A3"), ("A4", "A3")]:
            for scope in ["pooled", "q7", "c14", "l8"]:
                d = r[(r.claim_type == ct) & r.arch.isin([a, b])]
                if scope != "pooled":
                    d = d[d.mdl == scope]
                g = d.groupby(["mdl", "task_id", "arch"])[col].mean().unstack("arch").dropna()
                x = (g[a] - g[b]).values * 100
                n = len(x)
                rng = np.random.default_rng(7)
                bs = x[rng.integers(0, n, (20000, n))].mean(1)
                p = min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))
                p = max(p, 1 / 20000)
                rows.append(
                    dict(
                        defn=col,
                        claim=ct,
                        contrast=f"{a}-{b}",
                        scope=scope,
                        d=x.mean(),
                        lo=np.percentile(bs, 2.5),
                        hi=np.percentile(bs, 97.5),
                        p=p,
                    )
                )
T = pd.DataFrame(rows)
for col in T.defn.unique():
    for fam in ["pooled", "per_model"]:
        idx = (T.defn == col) & (
            (T.scope == "pooled") if fam == "pooled" else (T.scope != "pooled")
        )
        T.loc[idx, "p_holm"] = multipletests(T.loc[idx, "p"], method="holm")[1]
T["supported"] = (T.d.abs() >= 5) & ((T.lo > 0) | (T.hi < 0))
T["supported_holm"] = T.supported & (T.p_holm < 0.05)
T.to_csv("holm_boot.csv", index=False)
x = T[T.defn == "s_report"]
print(
    "pooled supported:",
    x[(x.scope == "pooled")].supported.sum(),
    "still after Holm:",
    x[(x.scope == "pooled")].supported_holm.sum(),
)
print(
    "per-model supported:",
    x[(x.scope != "pooled")].supported.sum(),
    "still after Holm:",
    x[(x.scope != "pooled")].supported_holm.sum(),
)
print(x[(x.scope != "pooled") & x.supported & ~x.supported_holm].round(3).to_string())
print(
    x[x.scope == "pooled"][
        [
            "claim",
            "contrast",
            "d",
            "lo",
            "hi",
            "p",
            "p_holm",
            "supported",
            "supported_holm",
        ]
    ]
    .round(4)
    .to_string()
)
