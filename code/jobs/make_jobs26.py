"""Prepare notebook jobs for the environment comparison on repeated tasks (v26).

Historical builder. Input paths and external dependencies vary by wave.
"""

import json
import os
import make_jobs24 as M

mj = M.mj
print("exp24a md5:", M.exp("exp_t0v24a.py"))
CL = ["deprecated_api", "wrong_signature", "package_hallucination", "wrong_return_type"]
GUARD = {"q7": 0.8, "c14": 1.3, "l8": 1.4}
order = []
for t, u in (("q7", "acct3"), ("c14", "acct1"), ("l8", "acct2")):
    m = M.RATE[t][0]
    runs = []
    for ds, d in (("humaneval", "he"), ("mbpp", "mb")):
        for c in CL:
            e = M.vrun(f"w_{t}_{d}_{c}", m, ds, "A1,A3", c, GUARD[t])
            e.update(T0_NTASKS="40", T0_SKIP="0")
            runs.append(e)
    slug = f"t0v26-{t}"
    dd, sz = mj.build(u, slug, runs)
    order.append([slug, u, 1])
    print(u, slug, len(runs), "runs", f"{sz / 1e3:.0f} kB")
p = os.path.join(M.HERE, "jobs24_order.json")
prev = json.load(open(p))
seen = {x[0] for x in order}
json.dump(order + [x for x in prev if x[0] not in seen], open(p, "w"), indent=1)
