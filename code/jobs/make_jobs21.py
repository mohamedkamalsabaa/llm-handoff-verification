"""Prepare notebook jobs for the quantized model comparison on the first seed (v21).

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
EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v21.py"), "rb").read()
MD5 = hashlib.md5(EXP).hexdigest()
T4 = "wrong_signature,package_hallucination,deprecated_api,wrong_return_type"
# account -> model (fixed Oct 2026). active = active parameters for est_flops (2 * N_active * tokens)
MODELS = {
    "acct1": dict(
        key="qwen36-35b-a3b",
        repo="unsloth/Qwen3.6-35B-A3B-GGUF",
        pat="UD-Q4_K_XL",
        active="3e9",
        kw='{"enable_thinking": false}',
    ),
    "acct2": dict(
        key="qwen38-27b",
        repo="unsloth/Qwen3.8-27B-GGUF",
        pat="UD-Q4_K_XL",
        active="27e9",
        kw='{"enable_thinking": false}',
    ),
    "acct3": dict(
        key="gpt-oss-20b",
        repo="ggml-org/gpt-oss-20b-GGUF",
        pat="mxfp4",
        active="3.6e9",
        kw='{"reasoning_effort": "low"}',
    ),
    "acct4": dict(
        key="gemma4-12b",
        repo="unsloth/gemma-4-12b-it-GGUF",
        pat="Q4_K_M",
        active="12e9",
        kw='{"enable_thinking": false}',
    ),
}


def run(
    tag,
    m,
    ntasks,
    frames,
    archs,
    ctypes,
    budget,
    conds="inject",
    seeds="1",
    nboot="200",
):
    return {
        "RUN_TAG": tag,
        "EXP_BACKEND": "llamacpp",
        "T0_MODEL": m["repo"],
        "T0_DATASET": "humaneval",
        "T0_SPEC_VIS": "none",
        "T0_ARCHS": archs,
        "T0_CTYPES": ctypes,
        "T0_NTASKS": str(ntasks),
        "T0_SEEDS": seeds,
        "T0_SEED_OFFSET": "0",
        "T0_FRAMES": frames,
        "T0_CONDS": conds,
        "T0_NBOOT": nboot,
        "T0_WORK": f"/kaggle/working/{tag}",
        "TIME_BUDGET_H": str(budget),
        "LLAMA_ACTIVE_PARAMS": m["active"],
        "LLAMA_CHAT_KWARGS": m["kw"],
        "LLAMA_PARALLEL": "4",
    }


def pilot_jobs():
    return {
        u: (
            f"t0v21-pilot-{m['key']}",
            [
                run(
                    f"pilot_{m['key'].replace('-', '_')}",
                    m,
                    10,
                    "plain,hedged_suffix",
                    "A1",
                    "wrong_signature",
                    1.0,
                )
            ],
        )
        for u, m in MODELS.items()
    }


FR = {
    "single": "plain,hedged_suffix,fmt_assume,fmt_assume_hs",
    "two": "mc,mc_hs,mc_slot,mc_slot_hs",
    "late": "late,late_hs,late_slot,late_slot_hs",
}
# prereg-v21: GPU-hour guards per notebook (pilot-based estimates x ~2 margin, under the 12 h session cap)
BUDGET = {
    "qwen36-35b-a3b": 6.0,
    "gpt-oss-20b": 6.0,
    "gemma4-12b": 9.5,
    "qwen38-27b-a1": 8.0,
    "qwen38-27b-a3t": 10.5,
}


def full_jobs():
    """list of (slug, preferred_user, runs, model_user) in launch order: longest first so the long pole starts early"""
    J = []
    m = MODELS["acct2"]
    for arch in ("A3t", "A1"):
        for att in ("single", "two", "late"):
            b = BUDGET["qwen38-27b-" + arch.lower()]
            J.append(
                (
                    f"t0v21-qwen38-27b-{att}-{arch.lower()}",
                    "acct2" if arch == "A1" else "acct3",
                    [
                        run(
                            f"q38_{att}_{arch.lower()}",
                            m,
                            100,
                            FR[att],
                            arch,
                            T4,
                            b,
                            nboot="500",
                        )
                    ],
                    "acct2",
                )
            )
    for u in ("acct4", "acct1", "acct3"):
        m = MODELS[u]
        short = {"acct4": "g4", "acct1": "q36", "acct3": "goss"}[u]
        for att in ("two", "single", "late"):
            J.append(
                (
                    f"t0v21-{m['key']}-{att}",
                    u,
                    [
                        run(
                            f"{short}_{att}",
                            m,
                            100,
                            FR[att],
                            "A1,A3t",
                            T4,
                            BUDGET[m["key"]],
                            nboot="500",
                        )
                    ],
                    u,
                )
            )
    return J


LAUNCHER = r"""# %% [markdown]
# # __TITLE__
# v21: T0 harness (exp_t0v21.py, md5 __MD5__) with the llama.cpp backend (GGUF Q4, 2xT4 layer split). Binaries come from the private dataset llama-cpp-t4-bin (pinned commit).

# %%
import base64, hashlib, os, json, subprocess, sys, time, glob, shutil
raw = base64.b64decode("__SRC__"); assert hashlib.md5(raw).hexdigest() == "__MD5__", "embedded experiment source corrupted"
open("/kaggle/working/exp.py", "wb").write(raw); print("exp.py written, md5 __MD5__")
RUNS, M = __RUNS__, __MODEL__
t0 = time.time()
def sh(c, t=2400):
    r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t); print((r.stdout + r.stderr)[-1500:]); return r.returncode
sh("nvidia-smi --query-gpu=name,memory.total --format=csv")
sh("pip install -q datasets pandas numpy statsmodels matplotlib pyflakes nvidia-ml-py huggingface_hub")
os.makedirs("/kaggle/tmp", exist_ok=True)
sh("find /kaggle/input -maxdepth 4 | head -20")
src = glob.glob("/kaggle/input/**/llama-bin.tgz", recursive=True); assert src, "dataset llama-cpp-t4-bin not attached"
sh(f"tar xzf {src[0]} -C /kaggle/tmp && chmod +x /kaggle/tmp/bin/llama-* && cat /kaggle/tmp/bin/COMMIT.txt")
BIN = "/kaggle/tmp/bin/llama-server"
sh(f"LD_LIBRARY_PATH=/kaggle/tmp/bin ldd {BIN} | grep -i 'not found'")   # empty = all libs resolved

# %%
from huggingface_hub import HfApi, snapshot_download
fs = sorted(f for f in HfApi().list_repo_files(M["repo"]) if f.endswith(".gguf") and "mmproj" not in f.lower() and M["pat"].lower() in f.lower())
assert fs, "no GGUF matching " + M["pat"]
first = fs[0]; prefix = first.split("-00001-of-")[0] if "-00001-of-" in first else None
dl = [f for f in fs if prefix and f.startswith(prefix)] if prefix else [first]
d = snapshot_download(M["repo"], allow_patterns=dl, local_dir="/kaggle/tmp/model"); GGUF = os.path.join(d, first)
info = dict(repo=M["repo"], files=dl, size_gb=sum(os.path.getsize(os.path.join(d, f)) for f in dl) / 1e9, setup_min=(time.time() - t0) / 60)
json.dump(info, open("/kaggle/working/launcher_info.json", "w")); print(info)

# %%
codes = []
for run_env in RUNS:
    tag = run_env["RUN_TAG"]; os.makedirs(run_env["T0_WORK"] + "/t0_cache", exist_ok=True)
    e = dict(os.environ, **run_env, LLAMA_SERVER=BIN, LLAMA_GGUF=GGUF); e.pop("MPLBACKEND", None)
    print(f"===== run {tag} =====", flush=True)
    p = subprocess.Popen([sys.executable, "-u", "/kaggle/working/exp.py"], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd="/kaggle/working")
    with open(f"/kaggle/working/exp_log_{tag}.txt", "w") as log:
        for line in p.stdout: log.write(line); log.flush(); print(line, end="")
    codes.append((tag, p.wait(), run_env["T0_MODEL"])); print("exit code:", codes[-1], flush=True)
json.dump(codes, open("/kaggle/working/run_exit_codes.json", "w"))
if all(c != 0 for _, c, _ in codes): raise SystemExit("all runs failed - see exp_log_*.txt")
"""


def build(user, slug, runs, m):
    d = os.path.join(HERE, "jobs", slug)
    os.makedirs(d, exist_ok=True)
    s = (
        LAUNCHER.replace("__TITLE__", f"{slug}: " + ", ".join(r["RUN_TAG"] for r in runs))
        .replace("__SRC__", base64.b64encode(EXP).decode())
        .replace("__MD5__", MD5)
        .replace("__RUNS__", repr(runs))
        .replace("__MODEL__", repr(m))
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
        "dataset_sources": [f"{user}/llama-cpp-t4-bin"],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    json.dump(meta, open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
    return d, os.path.getsize(os.path.join(d, slug + ".ipynb"))


if __name__ == "__main__":
    print("exp md5:", MD5)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "pilot":
        for u, (slug, runs) in pilot_jobs().items():
            d, sz = build(u, slug, runs, MODELS[u])
            print(f"{u:16s} {slug:30s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
    elif mode == "full":
        order = []
        for slug, u, runs, mu in full_jobs():
            d, sz = build(u, slug, runs, MODELS[mu])
            order.append([slug, u])
            print(
                f"{u:16s} {slug:34s} budget={runs[0]['TIME_BUDGET_H']}h notebook={sz / 1e3:.0f} kB"
            )
        json.dump(order, open(os.path.join(HERE, "jobs21_order.json"), "w"), indent=1)
    else:
        sys.exit("usage: make_jobs21.py pilot|full")
