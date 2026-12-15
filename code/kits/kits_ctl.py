"""Manage external notebook jobs for the kits workflow.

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
KAGGLE = shutil.which("kaggle") or os.path.expanduser("~/.local/bin/kaggle")
USERS = [
    "acct1",
    "acct2",
    "acct3",
    "acct4",
    "acct5",
    "acct6",
    "acct7",
]  # the only accounts that may be used (acct5 added 17 Nov 2026, acct6 and acct7 19 Nov 2026,)
STATE = os.path.join(HERE, "kits_state.json")
KCFG = os.environ.get("KIT_KCFG", os.path.expanduser("~/kaggle_accounts"))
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
MAX_PER_USER = 2
MAX_ATTEMPTS = 3  # a step that fails the same way every time must not be relaunched forever


def cfgdir(user):
    d = os.path.expanduser("~/.kg_" + user)
    f = os.path.join(d, "kaggle.json")
    if not os.path.exists(f):
        src = os.path.join(KCFG, KCFG_SRC[user], KCFG_FILE.get(user, "kaggle.json"))
        if not os.path.exists(src):
            raise SystemExit(
                f"no credentials for {user}: put its kaggle.json in {os.path.dirname(src)} (it is copied, never printed)"
            )
        os.makedirs(d, exist_ok=True)
        shutil.copy(src, f)
        os.chmod(f, 0o600)
    return d


def k(user, *args, timeout=150):
    assert user in USERS, user
    r = subprocess.run(
        [KAGGLE, *args],
        env=dict(os.environ, KAGGLE_CONFIG_DIR=cfgdir(user)),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return (r.stdout + r.stderr).strip(), r.returncode


def load():
    return json.load(open(STATE)) if os.path.exists(STATE) else dict(jobs={}, blocked={})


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
    return c


def free_users(s):
    c = running_count(s)
    now = time.time()
    return [u for u in USERS if c[u] < MAX_PER_USER and s["blocked"].get(u, 0) < now]


def push(s, job, user, slug, src=None):
    base = os.path.join(HERE, "jobs_kits", job["base"])
    d = os.path.join(HERE, "jobs_kits", slug)
    meta = json.load(open(os.path.join(base, "kernel-metadata.json")))
    nb = meta["code_file"]
    if slug != job["base"]:
        os.makedirs(d, exist_ok=True)
        shutil.copy(os.path.join(base, nb), os.path.join(d, nb.replace(job["base"], slug)))
        nb = nb.replace(job["base"], slug)
    meta.update(
        id=f"{user}/{slug}",
        title=slug.replace("-", " "),
        code_file=nb,
        kernel_sources=[src] if src else [],
    )
    json.dump(meta, open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
    out, rc = k(user, "kernels", "push", "-p", d)
    if rc != 0 or "successfully" not in out.lower():
        if re.search(r"quota|limit|maximum|exceed", out, re.I):
            s["blocked"][user] = time.time() + 12 * 3600
        return False, out[:200]
    return True, out[:120]


def needs_resume(user, slug):
    """COMPLETE but some step failed / was skipped / stopped by the time guard. Downloads the attempt's whole output into
    results_kits/<attempt slug>/ (this Kaggle CLI has no --file-pattern) and reads kit_status.json from it."""
    dst = os.path.join(HERE, "results_kits", slug)
    p = os.path.join(dst, "kit_status.json")
    if not os.path.exists(p):
        os.makedirs(dst, exist_ok=True)
        out, rc = k(user, "kernels", "output", f"{user}/{slug}", "-p", dst, timeout=600)
    if not os.path.exists(p):
        print(f"{slug}: no kit_status.json in the output - treated as failed")
        return True
    st = json.load(open(p))
    bad = [
        x
        for x in st
        if any(w in x["status"] for w in ("resume", "failed", "skipped", "not started"))
    ]
    for x in bad:
        print(f"  {slug}: {x['tag']} -> {x['status']}")
    return bool(bad) or not st


def tick(s):
    for slug, j in s["jobs"].items():
        if j["state"] in ("complete", "pulled", "gave_up") or not j["attempts"]:
            continue
        a = j["attempts"][-1]
        a["status"] = kstatus(a["user"], a["slug"])
        if a["status"] == "COMPLETE":
            j["state"] = "failed" if needs_resume(a["user"], a["slug"]) else "complete"
        elif a["status"].startswith(("ERROR", "CANCEL")):
            j["state"] = "failed"
        else:
            j["state"] = "running"
        if j["state"] == "failed" and len(j["attempts"]) >= MAX_ATTEMPTS:
            j["state"] = "gave_up"
            print(
                f"{slug}: {MAX_ATTEMPTS} attempts failed - read the logs, fix, then reset its state"
            )
    for slug, j in s["jobs"].items():
        if j["state"] not in ("queued", "failed"):
            continue
        fu = free_users(s)
        if not fu:
            break
        prev = j["attempts"][-1] if j["attempts"] else None
        # a resume must run on the SAME account: Kaggle rejects another account's private notebook as an input
        if prev is not None:
            fu = [u for u in fu if u == prev["user"]]
        else:
            fu.sort(key=lambda u: u != j["pref"])
        for u in fu:
            n = len(j["attempts"])
            new = j["base"] if n == 0 else f"{j['base']}-r{n}"
            ok, msg = push(s, j, u, new, src=(f"{prev['user']}/{prev['slug']}" if prev else None))
            print(("PUSHED " if ok else "REFUSED ") + f"{new} on {u}: {msg}")
            if ok:
                j["attempts"].append(dict(user=u, slug=new, status="QUEUED", t=time.time()))
                j["state"] = "running"
                break
    save(s)


def table(s):
    for slug, j in s["jobs"].items():
        print(
            f"{slug:18s} {j['state']:9s} "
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
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "addall":
        order = (
            sys.argv[2]
            if len(sys.argv) > 2
            else os.path.join(HERE, "jobs_kits", "jobs_kits_order.json")
        )
        for slug, u in json.load(open(order)):
            assert u in USERS, u
            s["jobs"].setdefault(slug, dict(base=slug, pref=u, state="queued", attempts=[]))
        save(s)
        table(s)
    elif cmd == "add":
        assert sys.argv[3] in USERS
        s["jobs"][sys.argv[2]] = dict(
            base=sys.argv[2], pref=sys.argv[3], state="queued", attempts=[]
        )
        save(s)
    elif cmd == "tick":
        tick(s)
        table(s)
    elif cmd == "status":
        table(s)
    elif cmd == "pull":
        j = s["jobs"][sys.argv[2]]
        a = j["attempts"][-1]
        dst = os.path.join(HERE, "results_kits", a["slug"])
        if not os.path.exists(os.path.join(dst, "kit_status.json")):
            os.makedirs(dst, exist_ok=True)
            out, rc = k(
                a["user"], "kernels", "output", f"{a['user']}/{a['slug']}", "-p", dst, timeout=600
            )
            print(out[-300:], rc)
        if os.path.exists(os.path.join(dst, "kit_status.json")):
            j["state"] = "pulled"
            save(s)
            print("pulled into", dst)
    else:
        print(__doc__)
