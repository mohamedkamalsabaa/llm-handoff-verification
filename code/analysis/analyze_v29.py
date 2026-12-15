"""Summarize recorded outcomes for the specification visibility and uninstructed peer review (v29).

Keep the specification contrast separate from the uninstructed peer condition.
"""

import pandas as pd
import numpy as np
import glob
import json
import os
import sys
import difflib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "review_2026_12"))
from refine import ws_class

OUT = []


def p(*a):
    s = " ".join(map(str, a))
    print(s)
    OUT.append(s)


def mdl(m):
    return "q7" if "2.5-7B" in m else ("c14" if "Coder" in m else "l8")


def load(pat):
    rows = []
    for f in glob.glob(f"results/{pat}/**/t0_results/t0_runs.csv", recursive=True):
        d = pd.read_csv(f, low_memory=False)
        h = pd.read_csv(f.replace("t0_runs.csv", "t0_hops.csv"), low_memory=False)
        cl = json.load(open(f.replace("t0_runs.csv", "tasks_and_claims.json")))
        items = cl.items() if isinstance(cl, dict) else [(x["task_id"], x) for x in cl]
        C = {k: v.get("claim", v) for k, v in items}
        fin = h[h.hop == "reviewer_final"][["run", "detail"]]
        d = d.merge(fin, on="run", how="left")
        d["src"] = f.split("/")[1]

        def ref(x):
            if x.final_presence == "present":
                return 1.0
            if x.final_presence != "mutated":
                return 0.0
            if x.claim_type == "wrong_signature" and str(x.detail).startswith("other_signature:"):
                return (
                    1.0
                    if ws_class(
                        [q for q in str(x.detail).split(":", 1)[1].split(",") if q],
                        C[x.task_id],
                    )
                    == "adopted"
                    else 0.0
                )
            return 1.0 if x.claim_type == "wrong_return_type" else 0.0

        d["s_ref"] = [ref(x) for _, x in d.iterrows()]
        rows.append(d)
    d = pd.concat(rows, ignore_index=True)
    d["s_pre"] = d.final_presence.isin(["present", "mutated"]).astype(float)
    d["tp"] = d.task_pass.astype(str).str.lower().isin(["true", "1", "1.0"]).astype(float)
    d["m"] = d.model.map(mdl)
    d["blk"] = d.src.str.extract(r"t0v29-(\w)-")[0]
    return d


rng = np.random.default_rng(29)


def unit(d, col):
    return d.groupby(["m", "task_id"])[col].mean()


def diff(a, b, B=2000):
    """Resample model-task differences. A single generator preserves the planned order."""
    if not a.index.equals(b.index):
        raise ValueError("Mismatched model-task pairs in v29")
    j = pd.concat([a, b], axis=1, join="inner").dropna()
    x = (j.iloc[:, 0] - j.iloc[:, 1]).values * 100
    if len(x) == 0:
        return np.nan, np.nan, np.nan, 0
    bs = x[rng.integers(0, len(x), (B, len(x)))].mean(1)
    return x.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), len(x)


def show(name, A, B, col):
    out = []
    for sc in ["pooled", "q7", "c14", "l8"]:
        a = A if sc == "pooled" else A[A.m == sc]
        b = B if sc == "pooled" else B[B.m == sc]
        m, lo, hi, n = diff(unit(a, col), unit(b, col))
        ok = " *" if (abs(m) >= 5 and (lo > 0 or hi < 0)) else ""
        out.append(f"{sc} {m:+.1f} [{lo:+.1f},{hi:+.1f}] n={n}{ok}")
    p(f"  {name:34s} " + " | ".join(out))


d = load("t0v29-*")
p("v29 readout. runs:", len(d), "| per block x arch x claim:")
p(d.groupby(["blk", "claim_type", "arch"]).size().unstack().to_string())
for col, lab in (("s_pre", "PREREGISTERED survival"), ("s_ref", "REFINED survival")):
    p(f"\n===== {lab} =====")
    p(d.groupby(["blk", "claim_type", "arch"])[col].mean().mul(100).round(1).unstack().to_string())
    for ct in ["wrong_signature", "package_hallucination", "wrong_return_type"]:
        x = d[d.claim_type == ct]
        S, P = x[x.blk == "s"], x[x.blk == "p"]
        p(f"\n{ct}  (* = |d|>=5 and CI excludes 0)")
        show(
            "S-H1 A1 hidden(P) - A1 visible(S)",
            P[P.arch == "A1"],
            S[S.arch == "A1"],
            col,
        )
        show("S-H2 visible: A1 - A3", S[S.arch == "A1"], S[S.arch == "A3"], col)
        show("S-H3 visible: A1 - A2", S[S.arch == "A1"], S[S.arch == "A2"], col)
        show("S-H3 visible: A2 - A3", S[S.arch == "A2"], S[S.arch == "A3"], col)
        show("P-H1 hidden: A1s - A2", P[P.arch == "A1s"], P[P.arch == "A2"], col)
        show("P-H2 hidden: A1 - A1s", P[P.arch == "A1"], P[P.arch == "A1s"], col)
p("\n===== task pass (%) and tokens per run =====")
p(
    d.groupby(["blk", "arch"])
    .agg(
        task_pass=("tp", lambda x: round(100 * x.mean(), 1)),
        tokens=("total_tokens", "mean"),
        calls=("n_calls", "mean"),
    )
    .round(0)
    .to_string()
)
# reproduction vs t0v16 seed 0 (same plans)
# Derive the seed-zero reference from recorded outcomes instead of a serialized snapshot.
# The primary outcome includes altered claim patterns in both waves.
r16 = pd.read_csv("../data/paper_tables/bal_min.csv")
r16["mdl"] = r16.m.map({"Qwen-7B": "q7", "Coder-14B": "c14", "Llama-8B": "l8"})
if r16.mdl.isna().any():
    raise ValueError("Unrecognized deployment label in the seed-zero reference")
r16["s_report"] = r16.surv
r16 = r16[
    (r16.seed == 0)
    & r16.arch.isin(["A1", "A2"])
    & r16.claim_type.isin(["wrong_signature", "package_hallucination", "wrong_return_type"])
]
a = r16.groupby(["claim_type", "arch", "mdl"]).s_report.mean().mul(100).rename("v16_seed0")
b = (
    d[(d.blk == "p") & d.arch.isin(["A1", "A2"])]
    .groupby(["claim_type", "arch", "m"])
    .s_pre.mean()
    .mul(100)
    .rename("v29_P")
)
b.index = b.index.set_names(["claim_type", "arch", "mdl"])
j = pd.concat([a, b], axis=1)
j["diff"] = j.v29_P - j.v16_seed0
p("\n===== reproduction: block P vs t0v16 seed 0 (cells > 5 pp apart are a caveat) =====")
p(j.round(1).to_string())
open("results/v29_readout.txt", "w").write("\n".join(OUT))
