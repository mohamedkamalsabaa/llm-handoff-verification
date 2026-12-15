"""Build notebooks for the second SWE-bench seed."""

import os
import json
import sys

sys.argv = sys.argv[:1]
import make_jobs_kits as M

M.USERS = M.USERS + ["acct5", "acct6", "acct7"]
PARTS = {
    "o": ("swe_tasks.json.gz", 60, 9.0),
    "a": ("swe_tasks_ext_a.json.gz", 35, 6.0),
    "b": ("swe_tasks_ext_b.json.gz", 34, 6.0),
}
for nm, (fn, n, b) in PARTS.items():
    M.FILES[fn] = os.path.join(M.HERE, "swe", fn)
ASSIGN = {
    ("q7", "o"): "acct4",
    ("q7", "a"): "acct5",
    ("q7", "b"): "acct6",
    ("l8", "o"): "acct5",
    ("l8", "a"): "acct6",
    ("l8", "b"): "acct2",
    ("c14", "o"): "acct3",
    ("c14", "a"): "acct1",
    ("c14", "b"): "acct4",
}
order = []
for (m, nm), u in ASSIGN.items():
    fn, n, bud = PARTS[nm]
    s = M.step_exp(
        f"swe3{nm}_{m}",
        M.MODELS[m],
        bud,
        files=("exp_swe.py", fn),
        SWE_TASKS=f"{M.K}/{fn}",
        T0_NTASKS=n,
        T0_SEEDS=1,
        T0_SEED_OFFSET=1,
        T0_ARCHS="A1,A2,A3,A4",
        T0_CONDS="inject,clean",
        T0_CTYPES="fake_internal_api,wrong_kwarg,package_halluc",
        T0_MAXLEN=16384,
        T0_MAX_NEW=1536,
    )
    sz, md5s = M.build(u, f"kit-swe3{nm}-{m}", [s])
    order.append([f"kit-swe3{nm}-{m}", u])
    print(u, m, nm, f"{sz / 1e3:.0f} kB", md5s)
json.dump(order, open(os.path.join(M.OUTD, "jobs_kits_order_swe3.json"), "w"), indent=1)
