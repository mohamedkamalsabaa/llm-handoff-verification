"""Retain the preliminary CSV scoring protocol for historical comparison only.

Use data/detector_validation/validation.py for the manuscript analysis, which excludes V151
from detector scoring.
"""

import sys
import pandas as pd
import numpy as np

a, b, k = (pd.read_csv(f) for f in sys.argv[1:4])
m = (
    a[["id", "label_present"] + (["label_agreed"] if "label_agreed" in a else [])]
    .merge(b[["id", "label_present"]], on="id", suffixes=("_1", "_2"))
    .merge(k, on="id")
)
x, y = m.label_present_1.astype(int), m.label_present_2.astype(int)
po = (x == y).mean()
pe = x.mean() * y.mean() + (1 - x.mean()) * (1 - y.mean())
print(f"n={len(m)}  raw agreement={po:.3f}  Cohen kappa={(po - pe) / (1 - pe):.3f}")
print("disagreements:", m.loc[x != y, "id"].tolist())
if "label_agreed" in m:
    g = m.label_agreed.astype(int)
    det = (
        m.detector_survival.astype(int)
        if "detector_survival" in m
        else m.final_presence.isin(["present", "mutated"]).astype(int)
    )
    tp, fp, fn, tn = (
        ((det == 1) & (g == 1)).sum(),
        ((det == 1) & (g == 0)).sum(),
        ((det == 0) & (g == 1)).sum(),
        ((det == 0) & (g == 0)).sum(),
    )
    print(
        f"detector vs agreed: TP={tp} FP={fp} FN={fn} TN={tn}  precision={tp / max(tp + fp, 1):.3f} recall={tp / max(tp + fn, 1):.3f} accuracy={(tp + tn) / len(m):.3f}"
    )
    if "refined" in m:
        rf = m.refined.isin(["adopted", "adopted_other_type"]).astype(int)
        print("refined rule vs agreed: accuracy", round((rf == g).mean(), 3))
    ct = "claim_type" if "claim_type" in m else None
    if ct:
        print(
            m.assign(det=det, g=g)
            .groupby(ct)
            .apply(lambda d: pd.Series(dict(n=len(d), acc=(d.det == d.g).mean())))
            .round(2)
        )
