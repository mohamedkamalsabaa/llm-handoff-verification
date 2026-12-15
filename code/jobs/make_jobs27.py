"""Prepare notebook jobs for the extended BigCodeBench-Hard package stratum (v27).

Historical builder. Input paths and external dependencies vary by wave.
"""

import os
import sys
import json

sys.argv = [sys.argv[0], "x"]
import make_jobs as mj

EXTRA = " scikit-learn requests seaborn nltk faker beautifulsoup4 psutil flask pytz opencv-python-headless rsa wordcloud geopandas soundfile regex xlwt pyquery python-Levenshtein python-docx lxml"
old = 'pyflakes nvidia-ml-py")'
assert mj.LAUNCHER.count(old) == 1, mj.LAUNCHER.count(old)
mj.LAUNCHER = mj.LAUNCHER.replace(old, "pyflakes nvidia-ml-py" + EXTRA + '")')
# Reuse the v18 design with a distinct, explicitly selected task stratum.
os.environ["T0_BCB_TASKS"] = os.path.join(
    mj.HERE, "results", "t0v27-bcb-prep", "bcb_tasks_new.json"
)
from make_jobs18 import Q7, C14, Q3, GROUPS, N_TASKS, run, build18, HERE

ASSIGN = {"q7": ("acct7", 1.2), "c14": ("acct1", 1.8), "q3": ("acct3", 1.2)}
order = []
for t, m in (("q7", Q7), ("c14", C14), ("q3", Q3)):
    u, bud = ASSIGN[t]
    for gi, g in enumerate(GROUPS):
        slug = f"t0v27-bcb-{t}-{'ab'[gi]}"
        runs = [
            run(f"bcbx_{t}_{c}", m, c, "A1,A2,A3,A4", "full", N_TASKS, 2, "inject", bud) for c in g
        ]
        uu = u if gi == 0 else {"q7": "acct2", "c14": "acct4", "q3": "acct5"}[t]
        print(slug, uu, N_TASKS, f"{build18(uu, slug, runs) / 1e3:.0f} kB")
        order.append([slug, uu, 1])
json.dump(order, open(os.path.join(HERE, "jobs27_order.json"), "w"), indent=1)
