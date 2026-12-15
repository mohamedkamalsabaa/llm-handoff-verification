"""Prepare notebook jobs for the retry allocation for incomplete jobs (v24r).

Historical builder. Input paths and external dependencies vary by wave.
"""

import json
import os
import make_jobs24 as M

mj = M.mj
print("exp24a md5:", M.exp("exp_t0v24a.py"))
order = []
for t, u in (("c14", "acct1"), ("l8", "acct2"), ("q7", "acct3")):
    m, he_h, he_g, mb_h, mb_g = M.RATE[t]
    runs = [
        M.vrun(
            f"a_{t}_mb_wrong_return_type",
            m,
            "mbpp",
            "A1,A2,A3,A4",
            "wrong_return_type",
            mb_g,
        )
    ]
    slug = f"t0v24a-t1-{t}-mb-3"
    d, sz = mj.build(u, slug, runs)
    order.append([slug, u, 1])
    print(u, slug, f"{sz / 1e3:.0f} kB")
p = os.path.join(M.HERE, "jobs24_order.json")
prev = json.load(open(p))
seen = {x[0] for x in order}
json.dump(order + [x for x in prev if x[0] not in seen], open(p, "w"), indent=1)
