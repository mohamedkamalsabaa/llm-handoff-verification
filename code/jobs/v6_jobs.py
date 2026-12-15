"""Manage external notebook jobs for the v6 workflow.

This controller can affect remote jobs. It is excluded from the offline analysis.
"""

import json
import os
import sys
import glob
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
KCFG = os.path.expanduser("~/kaggle_accounts")
KAGGLE = os.path.expanduser("~/.local/bin/kaggle")
API = os.path.join(os.path.dirname(os.path.dirname(HERE)), "API")
JOBS = {
    os.path.basename(d): json.load(open(os.path.join(d, "kernel-metadata.json")))["id"]
    for d in sorted(glob.glob(os.path.join(HERE, "jobs", "*")))
}


def k(user, *args):
    r = subprocess.run(
        [KAGGLE, *args],
        env=dict(os.environ, KAGGLE_CONFIG_DIR=os.path.join(KCFG, user)),
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = r.stdout + r.stderr
    for f in glob.glob(os.path.join(API, "*.json")):
        key = json.load(open(f)).get("key", "")
        if key:
            out = out.replace(key, "***")
    return out.strip()


cmd = sys.argv[1]
if cmd == "status":
    for s, i in JOBS.items():
        print(f"{s:22s} {i:40s}", k(i.split("/")[0], "kernels", "status", i).split("\n")[-1][-60:])
elif cmd == "push":
    s = sys.argv[2]
    print(k(JOBS[s].split("/")[0], "kernels", "push", "-p", os.path.join(HERE, "jobs", s)))
elif cmd == "pull":
    for s in JOBS if sys.argv[2] == "all" else [sys.argv[2]]:
        dst = os.path.join(HERE, "results", s)
        os.makedirs(dst, exist_ok=True)
        print(s, k(JOBS[s].split("/")[0], "kernels", "output", JOBS[s], "-p", dst)[-300:])
