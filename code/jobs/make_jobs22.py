"""Prepare notebook jobs for the quantized model comparison on the second seed (v22).

Historical builder. Input paths and external dependencies vary by wave.
"""

import json
import os
import make_jobs21 as M21

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__":
    print("exp md5:", M21.MD5)
    J = M21.full_jobs()
    # launch order: Qwen3.8 (long pole) first, then Gemma 4, gpt-oss, Qwen3.6 last
    rank = lambda sl: 0 if "qwen38" in sl else 1 if "gemma4" in sl else 2 if "gpt-oss" in sl else 3
    J.sort(key=lambda j: rank(j[0]))
    order = []
    for slug, u, runs, mu in J:
        slug = slug.replace("t0v21-", "t0v22-")
        for r in runs:
            r["RUN_TAG"] = "s1_" + r["RUN_TAG"]
            r["T0_SEED_OFFSET"] = "1"
            r["T0_SEEDS"] = "1"
            r["T0_WORK"] = "/kaggle/working/" + r["RUN_TAG"]
        d, sz = M21.build(u, slug, runs, M21.MODELS[mu])
        order.append([slug, u])
        print(
            f"{u:16s} {slug:34s} seed_off={runs[0]['T0_SEED_OFFSET']} budget={runs[0]['TIME_BUDGET_H']}h {sz / 1e3:.0f} kB"
        )
    json.dump(order, open(os.path.join(HERE, "jobs22_order.json"), "w"), indent=1)
