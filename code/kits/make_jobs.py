"""Assemble notebook payloads and metadata for the historical job builders.

This builder prepares local files. Separate controllers manage remote execution.
"""

import base64
import gzip
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v6.py"), "rb").read()
MD5 = hashlib.md5(EXP).hexdigest()
V5 = os.path.join(ROOT, "results", "v5")

Q7, C14, L8 = (
    "Qwen/Qwen2.5-7B-Instruct",
    "Qwen/Qwen2.5-Coder-14B-Instruct-AWQ",
    "meta-llama/Llama-3.1-8B-Instruct",
)
NEW = "deprecated_api,package_hallucination,fake_kwarg,wrong_return_type,false_behavior"
OLD = "fake_api,wrong_signature"


def run(
    tag,
    model,
    ds,
    archs,
    ctypes,
    spec="none",
    budget=10.5,
    embed_from=None,
    seed_from=None,
):
    e = {
        "RUN_TAG": tag,
        "T0_MODEL": model,
        "T0_SPEC_VIS": spec,
        "T0_ARCHS": archs,
        "T0_CTYPES": ctypes,
        "T0_NTASKS": "150",
        "T0_NBOOT": "500",
        "T0_DATASET": ds,
        "T0_WORK": f"/kaggle/working/{tag}",
        "TIME_BUDGET_H": str(budget),
    }
    if embed_from:
        e["_EMBED"] = (
            embed_from  # v5 cache dir whose planner + latency model are reused (identical task/claim assignment, verified)
        )
    if seed_from:
        e["_SEED_FROM"] = (
            seed_from  # earlier run tag in this job whose planner cache is copied (paired plans across spec levels)
        )
    return e


def v5cache(job, tag):
    return os.path.join(V5, job, tag, "t0_cache")


JOBS = {
    # Wave A: de-confound 2x2 (A2, A2r, A4, A4n) on the exact v5 plans
    ("acct8", "t0v6-deconf-q7"): [
        run(
            "dq7_he",
            Q7,
            "humaneval",
            "A2,A2r,A4,A4n",
            OLD,
            budget=5.0,
            embed_from=v5cache("t0v5-q7-he", "q7_he"),
        ),
        run(
            "dq7_mb",
            Q7,
            "mbpp",
            "A2,A2r,A4,A4n",
            OLD,
            budget=5.0,
            embed_from=v5cache("t0v5-q7-mb", "q7_mb"),
        ),
    ],
    ("acct3", "t0v6-deconf-c14-he"): [
        run(
            "dc14_he",
            C14,
            "humaneval",
            "A2,A2r,A4,A4n",
            OLD,
            budget=10.5,
            embed_from=v5cache("t0v5-c14-he", "c14_he"),
        )
    ],
    ("acct1", "t0v6-deconf-c14-mb"): [
        run(
            "dc14_mb",
            C14,
            "mbpp",
            "A2,A2r,A4,A4n",
            OLD,
            budget=10.5,
            embed_from=v5cache("t0v5-c14-mb", "c14_mb"),
        )
    ],
    # Wave B: third model family, full v5 design + de-confound arms
    ("acct4", "t0v6-llama-he"): [run("l8_he", L8, "humaneval", "A1,A1p,A2,A2r,A3,A4,A4n,A5", OLD)],
    ("acct8", "t0v6-llama-mb"): [run("l8_mb", L8, "mbpp", "A1,A1p,A2,A2r,A3,A4,A4n,A5", OLD)],
    # Wave C: five new claim types x 3 models x 2 datasets
    ("acct5", "t0v6-claims-q7-he"): [run("cq7_he", Q7, "humaneval", "A1,A2,A3,A4", NEW)],
    ("acct5", "t0v6-claims-q7-mb"): [run("cq7_mb", Q7, "mbpp", "A1,A2,A3,A4", NEW)],
    ("acct4", "t0v6-claims-c14-he"): [run("cc14_he", C14, "humaneval", "A1,A2,A3,A4", NEW)],
    ("acct3", "t0v6-claims-c14-mb"): [run("cc14_mb", C14, "mbpp", "A1,A2,A3,A4", NEW)],
    # second wave (queued once a slot frees)
    ("acct1", "t0v6-claims-l8-he"): [run("cl8_he", L8, "humaneval", "A1,A2,A3,A4", NEW)],
    ("acct4", "t0v6-claims-l8-mb"): [run("cl8_mb", L8, "mbpp", "A1,A2,A3,A4", NEW)],
    # Wave D: signature position, A1 only, wrong_signature only, both Qwen models; plans shared across the 3 levels
    ("acct5", "t0v6-sigpos"): [
        run(
            "sp_q7_full",
            Q7,
            "humaneval",
            "A1",
            "wrong_signature",
            spec="full",
            budget=1.6,
        ),
        run(
            "sp_q7_top",
            Q7,
            "humaneval",
            "A1",
            "wrong_signature",
            spec="full_sigtop",
            budget=1.4,
            seed_from="sp_q7_full",
        ),
        run(
            "sp_q7_end",
            Q7,
            "humaneval",
            "A1",
            "wrong_signature",
            spec="full_sigend",
            budget=1.4,
            seed_from="sp_q7_full",
        ),
        run(
            "sp_c14_full",
            C14,
            "humaneval",
            "A1",
            "wrong_signature",
            spec="full",
            budget=2.4,
        ),
        run(
            "sp_c14_top",
            C14,
            "humaneval",
            "A1",
            "wrong_signature",
            spec="full_sigtop",
            budget=2.0,
            seed_from="sp_c14_full",
        ),
        run(
            "sp_c14_end",
            C14,
            "humaneval",
            "A1",
            "wrong_signature",
            spec="full_sigend",
            budget=2.0,
            seed_from="sp_c14_full",
        ),
    ],
}

LAUNCHER = r"""# %% [markdown]
# # __TITLE__
# T0 v6 (pre-registered in PREREG_v6.md, frozen before launch). The experiment runs as a subprocess in an isolated venv with pinned vLLM 0.8.5.post1.
# Every stage is cached to JSONL; attach this notebook's output as an input to resume.

# %%
import base64, gzip, hashlib, os, json
SRC = "__SRC__"
raw = base64.b64decode(SRC); assert hashlib.md5(raw).hexdigest() == "__MD5__", "embedded experiment source corrupted"
open("/kaggle/working/exp.py", "wb").write(raw); print("exp.py written, md5 __MD5__")
EMBED = json.loads(gzip.decompress(base64.b64decode("__EMBED__")).decode())   # {run_tag: {file: text}} - reused v5 planner caches
print("embedded caches:", {k: list(v) for k, v in EMBED.items()})

# %%
import subprocess, sys, time, glob, shutil
VLLM_VER, VLLM_ENV, TEST_ENV = '0.8.5.post1', {'VLLM_USE_V1': '0', 'VLLM_WORKER_MULTIPROC_METHOD': 'fork'}, __RUNS__
V = "/kaggle/tmp/venv"; t0 = time.time(); os.makedirs("/kaggle/tmp", exist_ok=True)
CLEAN = "env -u PYTHONPATH -u UV_SYSTEM_PYTHON "
def sh(c, t=2400):
    r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t); print((r.stdout + r.stderr)[-1500:]); return r.returncode
sh("pip install -q uv")
rc = sh(CLEAN + f"uv venv -q --python 3.12 {V} && " + CLEAN + f"uv pip install -q --python {V}/bin/python 'vllm=={VLLM_VER}' 'transformers<4.57' accelerate datasets pandas numpy statsmodels matplotlib pyflakes nvidia-ml-py")
ok = rc == 0 and sh(CLEAN + f"{V}/bin/python -c 'import vllm, datasets, pandas, statsmodels, pyflakes, pynvml; print(\"vllm\", vllm.__version__)'") == 0
PY = f"{V}/bin/python" if ok else sys.executable
env = dict(os.environ); env.pop("MPLBACKEND", None)
if ok:
    env.pop("PYTHONPATH", None); env.update(VLLM_ENV)
else:
    env["EXP_BACKEND"] = "transformers"
try:
    from kaggle_secrets import UserSecretsClient
    _hf = UserSecretsClient().get_secret("HF_TOKEN")
except Exception:
    _hf = None
if _hf: env["HF_TOKEN"] = _hf; env["HUGGING_FACE_HUB_TOKEN"] = _hf   # passed to the subprocess only; never printed or saved
print("HF token from Kaggle secret:", "present" if _hf else "absent (fine for ungated models)")
print("venv ok:", ok, "| python:", PY, "| setup %.1f min" % ((time.time() - t0) / 60))
json.dump(dict(venv_ok=ok, vllm=VLLM_VER if ok else None, setup_min=(time.time() - t0) / 60, hf_token=bool(_hf)), open("/kaggle/working/launcher_info.json", "w"))

# %%
codes = []
for i, run_env in enumerate(TEST_ENV):
    run_env = dict(run_env); tag = run_env["RUN_TAG"]
    os.makedirs(run_env["T0_WORK"] + "/t0_cache", exist_ok=True)
    if run_env.get("T0_MODEL", "").startswith("meta-llama/") and not _hf:
        run_env["T0_MODEL"] = "unsloth/Llama-3.1-8B-Instruct"   # same weights, ungated mirror; recorded in the run log and outputs
        print("no HF token: using ungated mirror", run_env["T0_MODEL"])
    for fn, txt in EMBED.get(tag, {}).items():
        dst = os.path.join(run_env["T0_WORK"], "t0_cache", fn)
        if not os.path.exists(dst): open(dst, "w").write(txt); print("reused v5 cache:", tag, fn)
    src = run_env.pop("_SEED_FROM", None); run_env.pop("_EMBED", None)
    if src:
        for fn in ("planner.jsonl", "latency_model.json"):
            s = f"/kaggle/working/{src}/t0_cache/{fn}"; d = os.path.join(run_env["T0_WORK"], "t0_cache", fn)
            if os.path.exists(s) and not os.path.exists(d): shutil.copy(s, d); print("shared plans from", src, fn)
    e = dict(env, **run_env)
    print(f"===== run {tag} =====", flush=True)
    p = subprocess.Popen([PY, "-u", "/kaggle/working/exp.py"], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd="/kaggle/working")
    with open(f"/kaggle/working/exp_log_{tag}.txt", "w") as log:
        for line in p.stdout:
            log.write(line); log.flush()
            if not line.startswith(("INFO", "(VllmWorker", "WARNING", "DEBUG")): print(line, end="")
    codes.append((tag, p.wait(), run_env["T0_MODEL"])); print("exit code:", codes[-1], flush=True)
json.dump(codes, open("/kaggle/working/run_exit_codes.json", "w"))
if all(c != 0 for _, c, _ in codes): raise SystemExit("all runs failed - see exp_log_*.txt")
"""


def build(user, slug, runs):
    """Serialize an experiment and its configuration without submitting a job."""
    d = os.path.join(os.environ.get("T0_JOB_OUTPUT", os.path.join(HERE, "jobs")), slug)
    os.makedirs(d, exist_ok=True)
    embed = {}
    for r in runs:
        if "_EMBED" in r:
            embed[r["RUN_TAG"]] = {
                fn: open(os.path.join(r["_EMBED"], fn)).read()
                for fn in ("planner.jsonl", "latency_model.json")
            }
    clean_runs = [{k: v for k, v in r.items() if k != "_EMBED"} for r in runs]
    s = (
        LAUNCHER.replace(
            "T0 v6 (pre-registered in PREREG_v6.md, frozen before launch).",
            "Study configuration recorded in the job manifest.",
        )
        .replace("__TITLE__", f"{slug}: " + ", ".join(r["RUN_TAG"] for r in runs))
        .replace("__SRC__", base64.b64encode(EXP).decode())
        .replace("__MD5__", MD5)
        .replace(
            "__EMBED__",
            base64.b64encode(gzip.compress(json.dumps(embed).encode(), mtime=0)).decode(),
        )
        .replace("__RUNS__", repr(clean_runs))
    )
    py = os.path.join(d, slug + ".py")
    open(py, "w").write(s)
    subprocess.run(
        [
            sys.executable,
            os.path.join(os.path.dirname(__file__), "..", "jobs", "py2nb_plain.py"),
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
    return d, os.path.getsize(os.path.join(d, slug + ".ipynb"))


if __name__ == "__main__":
    print("exp md5:", MD5)
    for (u, slug), runs in JOBS.items():
        d, sz = build(u, slug, runs)
        print(f"{u:16s} {slug:22s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
