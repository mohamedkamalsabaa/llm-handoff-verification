"""Prepare notebook jobs for the diagnostic follow-up on claim framing (v15g).

Historical builder. Input paths and external dependencies vary by wave.
"""

import base64
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v15g.py"), "rb").read()
MD5 = hashlib.md5(EXP).hexdigest()
USER, SLUG = "acct2", "t0v15g-gemini"
T4 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"


def run(tag, archs, frames):
    return {
        "RUN_TAG": tag,
        "T0_MODEL": "gemini-api",
        "T0_SPEC_VIS": "none",
        "T0_ARCHS": archs,
        "T0_CTYPES": T4,
        "T0_NTASKS": "50",
        "T0_NBOOT": "500",
        "T0_DATASET": "humaneval",
        "T0_WORK": f"/kaggle/working/{tag}",
        "TIME_BUDGET_H": "5.0",
        "T0_SEEDS": "1",
        "T0_FRAMES": frames,
        "T0_CONDS": "inject",
        "GEMINI_RPM": "6",
        "GEMINI_MODEL_PREF": "gemini-3.5-flash-lite,gemini-3.1-flash-lite",
    }


RUNS = [
    run("g_a1", "A1", "plain,hedged_suffix,hedge_strong"),
    run("g_slh", "SLH", "plain"),
]
LAUNCHER = r"""# %%
import base64, hashlib, json, os, subprocess, sys
SRC = "__SRC__"
raw = base64.b64decode(SRC); assert hashlib.md5(raw).hexdigest() == "__MD5__", "embedded experiment source corrupted"
open("/kaggle/working/exp.py", "wb").write(raw); print("exp.py written, md5 __MD5__")
try:
    from kaggle_secrets import UserSecretsClient
    KEY = UserSecretsClient().get_secret("GEMINI_API_KEY")
except Exception as e:
    raise SystemExit("Secret GEMINI_API_KEY is not attached to this notebook (Add-ons > Secrets, then toggle it on for this notebook): " + type(e).__name__)
RUNS = __RUNS__
codes = []
for run_env in RUNS:
    e = os.environ.copy(); e.update(run_env); e["GEMINI_API_KEY"] = KEY
    tag = run_env["RUN_TAG"]; print("=== run", tag, flush=True)
    p = subprocess.Popen([sys.executable, "-u", "/kaggle/working/exp.py"], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd="/kaggle/working")
    with open(f"/kaggle/working/exp_log_{tag}.txt", "w") as lf:
        for line in p.stdout:
            line = line.replace(KEY, "***")          # never let the key reach a log
            lf.write(line); print(line, end="")
    codes.append((tag, p.wait(), "gemini-api")); print("exit code:", codes[-1], flush=True)
json.dump(codes, open("/kaggle/working/run_exit_codes.json", "w"))
"""
if __name__ == "__main__":
    d = os.path.join(HERE, "jobs", SLUG)
    os.makedirs(d, exist_ok=True)
    s = (
        LAUNCHER.replace("__SRC__", base64.b64encode(EXP).decode())
        .replace("__MD5__", MD5)
        .replace("__RUNS__", repr(RUNS))
    )
    assert "AIza" not in s
    py = os.path.join(d, SLUG + ".py")
    open(py, "w").write(s)
    subprocess.run(
        [
            sys.executable,
            os.path.join(os.path.dirname(__file__), "py2nb_plain.py"),
            py,
            os.path.join(d, SLUG + ".ipynb"),
        ],
        check=True,
        capture_output=True,
    )
    meta = {
        "id": f"{USER}/{SLUG}",
        "title": SLUG.replace("-", " "),
        "code_file": SLUG + ".ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": False,
        "enable_tpu": False,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    json.dump(meta, open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
    print("exp15g md5:", MD5, "| built", d)
