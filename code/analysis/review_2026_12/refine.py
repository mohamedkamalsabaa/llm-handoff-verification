"""Distinguish literal adoption, reimplementation and ambiguous signature changes."""

from pathlib import Path
import pandas as pd
import numpy as np
import json
import gzip
import glob
import difflib
import re
from load16 import load, R


def claims(pat="t0v16-*"):
    tc = {}
    for f in glob.glob(R + f"/{pat}/*/t0_results/tasks_and_claims.json.gz"):
        ct = Path(f).parts[-3].split("_", 3)[-1]
        # Truncated attempts are quarantined. Any subsequent parse failure is unexpected.
        with gzip.open(f, "rt", encoding="utf-8") as stream:
            d = json.load(stream)
        items = d.items() if isinstance(d, dict) else [(x.get("task_id"), x) for x in d]
        for k, v in items:
            c = v.get("claim", v) if isinstance(v, dict) else v
            tc[(k, c.get("type", ct))] = c
    return tc


def _m(a, b):
    a, b = a.lower(), b.lower()
    if a == b:
        return 1.0
    if a.startswith(b) or b.startswith(a):
        return 0.9
    return difflib.SequenceMatcher(None, a, b).ratio()


def ws_class(params, c):
    """Classify a signature discrepancy using the recorded parameter evidence."""
    orig, inj = c["orig_params"], c["inj_params"]
    if params == inj:
        return "adopted"
    if params == orig:
        return "absent"
    if "strict" in inj and len(inj) == len(orig) + 1:
        return "adopted" if (len(params) == len(inj) or "strict" in params) else "absent"
    if len(params) != len(orig):
        return "unresolved"
    so = sum(_m(p, o) for p, o in zip(params, orig))
    si = sum(_m(p, o) for p, o in zip(params, inj))
    if abs(so - si) < 0.15:
        return "unresolved"
    return "adopted" if si > so else "absent"


def classify(row, c):
    ct, pres, det = row["claim_type"], row["final_presence"], str(row.get("detail", ""))
    if pres == "present":
        return "adopted"
    if pres == "absent":
        return "absent"
    if ct == "wrong_signature" and det.startswith("other_signature:") and c:
        ps = [p for p in det.split(":", 1)[1].split(",") if p]
        return ws_class(ps, c)
    if ct == "wrong_return_type":
        return "adopted_other_type"
    return "absent_reimplemented"


def build(pat="t0v16-*"):
    r = load("runs", pat)
    h = load("hops", pat)
    fin = h[h.hop == "reviewer_final"][["run", "cell", "job", "detail"]]
    r = r.merge(fin, on=["run", "cell", "job"], how="left")
    tc = claims(pat)
    r["refined"] = [classify(x, tc.get((x.task_id, x.claim_type), {})) for _, x in r.iterrows()]
    r["s_report"] = r.final_presence.isin(["present", "mutated"]).astype(float)
    r["s_strict"] = (r.final_presence == "present").astype(float)
    r["s_refined"] = r.refined.isin(["adopted", "adopted_other_type"]).astype(float)
    r["s_refined_hi"] = r.refined.isin(["adopted", "adopted_other_type", "unresolved"]).astype(
        float
    )
    r["tp"] = r.task_pass.astype(str).str.lower().isin(["true", "1", "1.0"]).astype(float)
    r["mdl"] = r.model.map(lambda m: "q7" if "2.5-7B" in m else ("c14" if "Coder" in m else "l8"))
    return r


def boot(r, col, a, b, ct, models=None, B=2000, seed=0):
    d = r[(r.claim_type == ct) & r.arch.isin([a, b])]
    if models:
        d = d[d.mdl.isin(models)]
    g = d.groupby(["mdl", "task_id", "arch"])[col].mean().unstack("arch").dropna()
    diff = (g[a] - g[b]).values * 100
    rng = np.random.default_rng(seed)
    n = len(diff)
    bs = diff[rng.integers(0, n, (B, n))].mean(1)
    return diff.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), n
