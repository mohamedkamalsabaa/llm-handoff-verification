"""Compare reported, refined and strict survival definitions within each claim class."""

import pandas as pd
import numpy as np
import sys
from refine import boot

r = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "r16.csv.gz", low_memory=False)
CT = [
    "fake_api",
    "wrong_signature",
    "deprecated_api",
    "package_hallucination",
    "wrong_return_type",
    "fake_kwarg",
    "false_behavior",
]
rows = []
for col in ["s_report", "s_refined", "s_strict"]:
    for ct in CT:
        surv = {
            a: round(100 * r[(r.claim_type == ct) & (r.arch == a)][col].mean(), 1)
            for a in ["A1", "A2", "A3", "A4"]
        }
        for a, b in [
            ("A1", "A3"),
            ("A2", "A3"),
            ("A4", "A3"),
            ("A1", "A2"),
            ("A1", "A4"),
        ]:
            m, lo, hi, n = boot(r, col, a, b, ct)
            sup = []
            for md in ["q7", "c14", "l8"]:
                mm, ml, mh, _ = boot(r, col, a, b, ct, [md])
                if (ml > 0 or mh < 0) and abs(mm) >= 5:
                    sup.append(("+" if mm > 0 else "-") + md)
            rows.append(
                dict(
                    defn=col,
                    claim=ct,
                    contrast=f"{a}-{b}",
                    d=round(m, 1),
                    lo=round(lo, 1),
                    hi=round(hi, 1),
                    models=" ".join(sup),
                    nsup=len(sup),
                    **{f"S_{k}": v for k, v in surv.items()},
                )
            )
out = pd.DataFrame(rows)
out.to_csv("contrasts_3defs.csv", index=False)
print(
    out[out.contrast.isin(["A1-A3", "A2-A3", "A4-A3"])]
    .pivot_table(
        index=["claim", "contrast"],
        columns="defn",
        values=["d", "nsup"],
        aggfunc="first",
    )
    .to_string()
)
