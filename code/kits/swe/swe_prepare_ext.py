"""Construct the additional SWE-bench issue set."""

import gzip
import json
import os
import random
import sys
import time
import importlib.util
import pandas as pd
import swe_prepare as P

CAP2 = {
    "django/django": 45,
    "sympy/sympy": 20,
    "sphinx-doc/sphinx": 12,
    "matplotlib/matplotlib": 10,
    "scikit-learn/scikit-learn": 10,
    "astropy/astropy": 8,
    "pydata/xarray": 8,
    "pytest-dev/pytest": 8,
    "pylint-dev/pylint": 4,
    "psf/requests": 4,
    "mwaskom/seaborn": 2,
    "pallets/flask": 1,
}
csv_path, old_path, out = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 90
CACHE = "swe_ext_cache.json"
t0 = time.time()
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
old = json.load(gzip.open(old_path, "rt"))
old_ids = {x["instance_id"] for x in old}
rows = pd.read_csv(csv_path).to_dict("records")
random.Random(P.SEED).shuffle(rows)
per_repo = {}
for x in old:
    per_repo[x["repo"]] = per_repo.get(x["repo"], 0) + 1
picked, reasons, done = [], {}, True
for row in rows:
    if row["instance_id"] in old_ids:
        continue
    if per_repo.get(row["repo"], 0) >= CAP2.get(row["repo"], 3):
        continue
    k = row["instance_id"]
    if k not in cache:
        if time.time() - t0 > 36:
            done = False
            break
        inst, why = P.build(row, len(old) + len(picked))
        cache[k] = [inst, why]
    inst, why = cache[k]
    reasons[why] = reasons.get(why, 0) + 1
    if inst is None:
        continue
    picked.append(inst)
    per_repo[row["repo"]] = per_repo.get(row["repo"], 0) + 1
    if len(picked) == N:
        break
json.dump(cache, open(CACHE, "w"))
if len(picked) == N or done:
    with gzip.open(out, "wt") as f:
        json.dump(picked, f)
    print(
        f"DONE picked {len(picked)}",
        {r: sum(1 for x in picked if x["repo"] == r) for r in CAP2},
        reasons,
    )
else:
    print("CONTINUE", len(picked), "of", N, "cached", len(cache))
