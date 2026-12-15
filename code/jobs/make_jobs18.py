"""Prepare notebook jobs for the initial BigCodeBench-Hard cohort (v18).

Historical builder. Input paths and external dependencies vary by wave.
"""

import base64
import gzip
import hashlib
import json
import os
import subprocess
import sys
import make_jobs as mj

HERE = mj.HERE
ROOT = mj.ROOT
mj.EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v18.py"), "rb").read()
mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
from pathlib import Path

DEFAULT_TASKS = Path(HERE) / "results" / "t0v18-bcb-prep" / "bcb_tasks.json"
BCB = Path(os.environ.get("T0_BCB_TASKS", DEFAULT_TASKS)).read_bytes()
N_TASKS = min(80, len(json.loads(BCB)))
Q7, C14, L8, Q3 = mj.Q7, mj.C14, mj.L8, "Qwen/Qwen3-8B"
CL5 = [
    "fake_api",
    "wrong_signature",
    "deprecated_api",
    "package_hallucination",
    "fake_kwarg",
]
GROUPS = [CL5[:3], CL5[3:]]


def run(tag, model, claim, archs, spec, ntasks, seeds, conds, budget):
    e = mj.run(tag, model, "bcb", archs, claim, spec=spec, budget=budget)
    e.update(
        T0_NTASKS=str(ntasks),
        T0_SEEDS=str(seeds),
        T0_CONDS=conds,
        T0_NBOOT="500",
        T0_POOL_ALL=",".join(CL5),
        T0_MAX_NEW="1536",
        T0_BCB_JSON="/kaggle/working/bcb_tasks.json",
        T0_AS_GB="6",
        T0_CPU_S="30",
        T0_RUN_TIMEOUT="45",
    )
    return e


def build18(user, slug, runs):
    d = os.path.join(HERE, "jobs", slug)
    os.makedirs(d, exist_ok=True)
    s = (
        mj.LAUNCHER.replace("__TITLE__", f"{slug}: " + ", ".join(r["RUN_TAG"] for r in runs))
        .replace("__SRC__", base64.b64encode(mj.EXP).decode())
        .replace("__MD5__", mj.MD5)
        .replace(
            "__EMBED__",
            base64.b64encode(gzip.compress(json.dumps({}).encode())).decode(),
        )
        .replace("__RUNS__", repr(runs))
    )
    s = s.replace(
        'print("embedded caches:"',
        'open("/kaggle/working/bcb_tasks.json", "wb").write(gzip.decompress(base64.b64decode("%s")))\nprint("embedded caches:"'
        % base64.b64encode(gzip.compress(BCB)).decode(),
        1,
    )
    py = os.path.join(d, slug + ".py")
    open(py, "w").write(s)
    subprocess.run(
        [
            sys.executable,
            os.path.join(os.path.dirname(__file__), "py2nb_plain.py"),
            py,
            os.path.join(d, slug + ".ipynb"),
        ],
        check=True,
        capture_output=True,
    )
    meta = {
        "id": f"{user}/{slug}",
        "title": slug.replace("-", " "),
        "code_file": slug + ".ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    json.dump(meta, open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
    return os.path.getsize(os.path.join(d, slug + ".ipynb"))


if __name__ == "__main__":
    mode = sys.argv[1]
    spec = sys.argv[2] if len(sys.argv) > 2 else "none"
    jobs = {}
    if mode == "smoke":
        jobs["t0v18-bcb-smoke"] = (
            "acct4",
            [
                run(
                    "sm_q7_none",
                    Q7,
                    "fake_api",
                    "A1,A3",
                    "none",
                    20,
                    1,
                    "inject,clean",
                    0.8,
                ),
                run(
                    "sm_q7_full",
                    Q7,
                    "fake_api",
                    "A1,A3",
                    "full",
                    20,
                    1,
                    "inject,clean",
                    0.8,
                ),
            ],
        )
    else:
        for t, m, bud in (("q7", Q7, 2.0), ("c14", C14, 3.0), ("q3", Q3, 2.0)):
            for gi, g in enumerate(GROUPS):
                jobs[f"t0v18-bcb-{t}-{'ab'[gi]}"] = (
                    "auto",
                    [
                        run(
                            f"bcb_{t}_{c}",
                            m,
                            c,
                            "A1,A2,A3,A4",
                            spec,
                            N_TASKS,
                            2,
                            "inject",
                            bud,
                        )
                        for c in g
                    ],
                )
    print("exp18 md5:", mj.MD5, "| tasks:", N_TASKS)
    for slug, (u, runs) in jobs.items():
        print(
            f"{slug:22s} {u:16s} runs={len(runs)} notebook={build18(u if u != 'auto' else 'acct4', slug, runs) / 1e3:.0f} kB"
        )
