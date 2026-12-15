"""Select valid SWE-bench retries and compute instance-level bootstrap contrasts."""

import glob
import os
import re

import numpy as np
import pandas as pd

ROOT = os.environ.get("T0_KIT_RESULTS", "results_kits")
OUT = os.path.join(ROOT, "_analysis")
os.makedirs(OUT, exist_ok=True)
B = 2000
lines = []
SHORT = {
    "Qwen2.5-7B-Instruct": "q7",
    "Llama-3.1-8B-Instruct": "l8",
    "Qwen2.5-Coder-14B-Instruct-AWQ": "c14",
}


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


def load(pattern, skip_first_swe=True):
    """largest copy per step tag; the FIRST attempt of kit-swe-* (kit-swe-q7, kit-swe-c14) used the invalid pre-D2 parser and is skipped (only the -r1 re-runs count)"""
    best = {}
    for f in sorted(
        glob.glob(os.path.join(ROOT, "**", "t0_results", "t0_runs.csv"), recursive=True)
    ):
        if skip_first_swe and re.search(r"/kit-swe-(q7|l8|c14)/", f.replace(os.sep, "/")):
            continue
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
        )
        out.append(d)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def per_task(d, col, a, b):
    d = d[d.arch.isin([a, b])].copy()
    d[col] = d[col].astype(float)
    g = d.groupby(["task_id", "arch"])[col].mean().unstack("arch")
    return (g[a] - g[b]).dropna()


def boot(x, rng, n=B):
    x = np.asarray(x, float)
    if len(x) == 0:
        return (np.nan,) * 3
    b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return x.mean() * 100, np.percentile(b, 2.5) * 100, np.percentile(b, 97.5) * 100


def ind(x, y, rng, n=B):
    bx = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    by = y[rng.integers(0, len(y), (n, len(y)))].mean(1)
    d = (bx - by) * 100
    return (x.mean() - y.mean()) * 100, np.percentile(d, 2.5), np.percentile(d, 97.5)


def hold(m, lo, hi):
    return "HOLDS" if abs(m) >= 5 and (lo > 0 or hi < 0) else ""
