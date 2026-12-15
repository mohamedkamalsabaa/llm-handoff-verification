"""Manage external notebook jobs for the kaggle workflow.

This controller can affect remote jobs. It is excluded from the offline analysis.
"""

import json
import os
import sys
import glob
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
API = os.path.join(os.path.dirname(HERE), "API")
KCFG = os.path.expanduser("~/kaggle_accounts")
KAGGLE = os.path.expanduser("~/.local/bin/kaggle")
JOBS = {
    t: json.load(open(os.path.join(HERE, t, "kernel-metadata.json")))
    for t in ("T0", "G1", "G2", "G4", "G1_v2", "G2_v2", "G4_v2")
    if os.path.exists(os.path.join(HERE, t, "kernel-metadata.json"))
}


def setup():
    for f in glob.glob(os.path.join(API, "*.json")):
        d = json.load(open(f))
        p = os.path.join(KCFG, d["username"])
        os.makedirs(p, exist_ok=True)
        q = os.path.join(p, "kaggle.json")
        open(q, "w").write(json.dumps({"username": d["username"], "key": d["key"]}))
        os.chmod(q, 0o600)
        print("configured account:", d["username"])


def k(user, *args):
    env = dict(os.environ, KAGGLE_CONFIG_DIR=os.path.join(KCFG, user))
    r = subprocess.run([KAGGLE, *args], env=env, capture_output=True, text=True)
    out = r.stdout + r.stderr
    for f in glob.glob(os.path.join(API, "*.json")):  # defensive redaction
        key = json.load(open(f)).get("key", "")
        if key:
            out = out.replace(key, "***")
    return out.strip()


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "setup":
        setup()
    elif cmd == "push":
        t = sys.argv[2]
        u = JOBS[t]["id"].split("/")[0]
        print(t, "->", u, ":", k(u, "kernels", "push", "-p", os.path.join(HERE, t)))
    elif cmd == "status":
        for t, m in JOBS.items():
            print(t, m["id"], ":", k(m["id"].split("/")[0], "kernels", "status", m["id"]))
    elif cmd == "pull":
        t = sys.argv[2]
        m = JOBS[t]
        dst = os.path.join(HERE, "results", t)
        os.makedirs(dst, exist_ok=True)
        print(k(m["id"].split("/")[0], "kernels", "output", m["id"], "-p", dst))
