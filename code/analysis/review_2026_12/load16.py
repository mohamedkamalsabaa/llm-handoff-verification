"""Identify each observed run by its study job and experimental cell."""

from pathlib import Path
import pandas as pd
import glob
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(
    os.path.join(HERE, "..", "..", "..", "data", "runs", "v6", "results")
)  # run tables of this repository


def load(kind, pat="t0v16-*"):
    fs = sorted(glob.glob(f"{R}/{pat}/*/t0_results/t0_{kind}.csv.gz"))
    out = []
    for f in fs:
        d = pd.read_csv(f, low_memory=False)
        parts = Path(f).parts
        d["job"] = parts[-4]
        d["cell"] = parts[-3]
        out.append(d)
    return pd.concat(out, ignore_index=True)
