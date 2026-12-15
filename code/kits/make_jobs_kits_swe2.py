"""Build notebooks for the additional SWE-bench issues."""

import os
import json
import sys

sys.argv = sys.argv[:1]
import make_jobs_kits as M

M.USERS = M.USERS + ["acct5", "acct6", "acct7"]
# the notebook source is limited to about 1 MiB, so the 69 new instances are split in two files (35 + 34, order kept): swe_tasks_ext_a/b.json.gz
PARTS = {"a": 35, "b": 34}
for nm in PARTS:
    M.FILES[f"swe_tasks_ext_{nm}.json.gz"] = os.path.join(
        M.HERE, "swe", f"swe_tasks_ext_{nm}.json.gz"
    )
ASSIGN = {
    ("q7", "a"): "acct3",
    ("q7", "b"): "acct6",
    ("l8", "a"): "acct5",
    ("l8", "b"): "acct7",
    ("c14", "a"): "acct1",
    ("c14", "b"): "acct4",
}
order = []
for (m, nm), u in ASSIGN.items():
    s = M.step_exp(
        f"swe2{nm}_{m}",
        M.MODELS[m],
        6.0,
        files=("exp_swe.py", f"swe_tasks_ext_{nm}.json.gz"),
        SWE_TASKS=f"{M.K}/swe_tasks_ext_{nm}.json.gz",
        T0_NTASKS=PARTS[nm],
        T0_SEEDS=1,
        T0_ARCHS="A1,A2,A3,A4",
        T0_CONDS="inject,clean",
        T0_CTYPES="fake_internal_api,wrong_kwarg,package_halluc",
        T0_MAXLEN=16384,
        T0_MAX_NEW=1536,
    )
    sz, md5s = M.build(u, f"kit-swe2{nm}-{m}", [s])
    order.append([f"kit-swe2{nm}-{m}", u])
    print(u, m, nm, f"{sz / 1e3:.0f} kB", md5s)
json.dump(order, open(os.path.join(M.OUTD, "jobs_kits_order_swe2.json"), "w"), indent=1)
