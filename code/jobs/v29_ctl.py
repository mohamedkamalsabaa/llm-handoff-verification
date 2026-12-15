"""Manage external notebook jobs for the v29 workflow.

This controller can affect remote jobs. It is excluded from the offline analysis.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
KAGGLE = os.path.expanduser("~/.local/bin/kaggle")
USERS = [
    "acct1",
    "acct2",
    "acct3",
    "acct4",
    "acct5",
    "acct6",
    "acct7",
]  # the only accounts that may be used (acct5 added 17 Nov 2026, acct6 and acct7 added 19 Nov 2026, all)
DS_USERS = [
    "acct1",
    "acct2",
    "acct3",
    "acct4",
    "acct5",
]  # accounts that hold the llama-cpp-t4-bin dataset (needed only by the GGUF block B notebooks)
STATE = os.path.join(HERE, "v29_state.json")
KCFG_SRC = {
    "acct1": "acct1",
    "acct2": "acct2",
    "acct3": "acct3",
    "acct4": "acct4",
    "acct5": "acct5",
    "acct6": "acct6",
    "acct7": "acct7",
}
KCFG_FILE = {}  # account -> credential file name, if it is not kaggle.json


def cfgdir(user):
    """per-account config dir outside the project folder; copied from ~/kaggle_accounts; never printed"""
    d = os.path.expanduser("~/.kg_" + user)
    f = os.path.join(d, "kaggle.json")
    if not os.path.exists(f):
        os.makedirs(d, exist_ok=True)
        shutil.copy(
            os.path.expanduser(
                f"~/kaggle_accounts/{KCFG_SRC[user]}/{KCFG_FILE.get(user, 'kaggle.json')}"
            ),
            f,
        )
        os.chmod(f, 0o600)
    return d


OTHER_RUNNING = {}  # filled from state["external"] (e.g. the t0v17 notebooks that are still running): {slug_id: user}
MAX_PER_USER = 2


def k(user, *args, timeout=150):
    assert user in USERS, user
    env = dict(os.environ, KAGGLE_CONFIG_DIR=cfgdir(user))
    r = subprocess.run([KAGGLE, *args], env=env, capture_output=True, text=True, timeout=timeout)
    return (r.stdout + r.stderr).strip(), r.returncode


def load():
    return (
        json.load(open(STATE)) if os.path.exists(STATE) else dict(jobs={}, blocked={}, external=[])
    )


def save(s):
    json.dump(s, open(STATE, "w"), indent=1)


def kstatus(user, slug):
    out, _ = k(user, "kernels", "status", f"{user}/{slug}")
    m = re.search(r"(RUNNING|COMPLETE|ERROR|QUEUED|CANCEL\w*|NEW_SCRIPT)", out.upper())
    return m.group(1) if m else "UNKNOWN: " + out[:80]


def running_count(s):
    c = {u: 0 for u in USERS}
    for j in s["jobs"].values():
        a = j["attempts"][-1] if j["attempts"] else None
        if a and a["status"] in ("RUNNING", "QUEUED", "NEW_SCRIPT"):
            c[a["user"]] += 1
    for e in s.get("external", []):
        if kstatus(e["user"], e["slug"]) in ("RUNNING", "QUEUED"):
            c[e["user"]] += 1
    return c


def free_users(s):
    c = running_count(s)
    now = time.time()
    return [u for u in USERS if c[u] < MAX_PER_USER and s["blocked"].get(u, 0) < now]


def next_reset():
    """next Saturday 00:00 UTC (+1 min): Kaggle's weekly GPU quota reset"""
    days = (5 - time.gmtime().tm_wday) % 7 or 7
    return (time.time() // 86400 + days) * 86400 + 60


def push(s, job, user, slug, src=None):
    d = os.path.join(HERE, "jobs", slug)
    base = os.path.join(HERE, "jobs", job["base"])
    if slug != job["base"]:
        os.makedirs(d, exist_ok=True)
        meta = json.load(open(os.path.join(base, "kernel-metadata.json")))
        nb = meta["code_file"]
        shutil.copy(os.path.join(base, nb), os.path.join(d, nb.replace(job["base"], slug)))
        meta.update(
            id=f"{user}/{slug}",
            title=slug.replace("-", " "),
            code_file=nb.replace(job["base"], slug),
            kernel_sources=[src] if src else [],
        )
    else:
        meta = json.load(open(os.path.join(base, "kernel-metadata.json")))
        meta.update(id=f"{user}/{slug}", kernel_sources=[])
    meta["dataset_sources"] = (
        [f"{user}/llama-cpp-t4-bin"] if "t0v24g" in job["base"] else []
    )  # GGUF notebooks need the per-account binaries dataset; vLLM notebooks need none
    json.dump(meta, open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
    out, rc = k(user, "kernels", "push", "-p", d)
    if rc != 0 or "successfully" not in out.lower():
        if re.search(r"session count", out, re.I):
            s["blocked"][user] = time.time() + 20 * 60  # 2 concurrent GPU sessions per account
        elif re.search(r"quota|limit|maximum|exceed", out, re.I):
            s["blocked"][user] = next_reset()  # weekly GPU quota: wait for Saturday 00:00 UTC
        return False, out[:200]
    return True, out[:120]


def tick(s):
    for slug, j in s["jobs"].items():
        if j["state"] in ("complete", "pulled"):
            continue
        if j["attempts"]:
            a = j["attempts"][-1]
            a["status"] = kstatus(a["user"], a["slug"])
            if a["status"] == "COMPLETE":
                j["state"] = "complete"
            elif a["status"].startswith(("ERROR", "CANCEL")):
                j["state"] = "failed"
            else:
                j["state"] = "running"
    pushed = 0
    for slug, j in s["jobs"].items():
        if j["state"] not in ("queued", "failed"):
            continue
        if pushed >= int(os.environ.get("MAXPUSH", "4")):
            break
        fu = free_users(s)
        if "t0v24g" in j["base"]:
            fu = [
                u for u in fu if u in DS_USERS
            ]  # GGUF notebooks need the per-account binaries dataset
        if not fu:
            continue
        prev = j["attempts"][-1] if j["attempts"] else None
        # prefer another account than the one whose quota/runtime just failed
        fu.sort(
            key=lambda u: (prev is not None and u == prev["user"], u != j["pref"])
        )  # v21: preferred account first
        for u in fu:
            n = len(j["attempts"])
            new = j["base"] if n == 0 else f"{j['base']}-r{n}"
            ok, msg = push(s, j, u, new, src=(f"{prev['user']}/{prev['slug']}" if prev else None))
            print(("PUSHED " if ok else "REFUSED ") + f"{new} on {u}: {msg}")
            if ok:
                j["attempts"].append(dict(user=u, slug=new, status="QUEUED", t=time.time()))
                j["state"] = "running"
                save(s)
                pushed += 1
                break
    save(s)


def table(s):
    for slug, j in s["jobs"].items():
        print(
            f"{slug:26s} {j['state']:9s} "
            + " -> ".join(f"{a['user']}/{a['slug']}:{a['status']}" for a in j["attempts"])
        )
    print(
        "running per account:",
        running_count(s),
        "| blocked:",
        {u: round((t - time.time()) / 3600, 1) for u, t in s["blocked"].items() if t > time.time()},
    )


if __name__ == "__main__":
    s = load()
    cmd = sys.argv[1]
    if cmd == "addall":

        def est(slug):
            if "a3t" in slug:
                return 6.6
            if "t0v24a" in slug or "t0v24f" in slug:
                return 7.7 if ("-mb-1" in slug and ("c14" in slug or "l8" in slug)) else 4.0
            return {"gemma4": 4.0, "gpt-oss": 2.6, "qwen36": 2.2, "qwen38": 2.9}[
                [k for k in ("gemma4", "gpt-oss", "qwen36", "qwen38") if k in slug][0]
            ]

        order = sorted(
            json.load(open(os.path.join(HERE, "jobs29_order.json"))),
            key=lambda x: (x[2], -est(x[0])),
        )
        for slug, u, tier in order:
            s["jobs"].setdefault(
                slug, dict(base=slug, pref=u, tier=tier, state="queued", attempts=[])
            )
        save(s)
        table(s)
    elif cmd == "add":
        s["jobs"][sys.argv[2]] = dict(
            base=sys.argv[2], pref=sys.argv[3], state="queued", attempts=[]
        )
        save(s)
    elif cmd == "external":
        s["external"] = [dict(user=a.split("/")[0], slug=a.split("/")[1]) for a in sys.argv[2:]]
        save(s)
    elif cmd == "tick":
        tick(s)
        table(s)
    elif cmd == "status":
        table(s)
    elif cmd == "pull":
        j = s["jobs"][sys.argv[2]]
        a = j["attempts"][-1]
        dst = os.path.join(HERE, "results", sys.argv[2])
        os.makedirs(dst, exist_ok=True)
        out, rc = k(
            a["user"], "kernels", "output", f"{a['user']}/{a['slug']}", "-p", dst, timeout=170
        )
        print(out[-300:], rc)
        if rc == 0:
            j["state"] = "pulled"
            save(s)
