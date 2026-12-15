"""Assemble the follow-up notebooks for the selected benchmark."""

import argparse
import base64
import gzip
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, "jobs_kits")
USERS = ["acct1", "acct2", "acct3", "acct4"]  # the only accounts that may be used

Q7, C14, L8 = (
    "Qwen/Qwen2.5-7B-Instruct",
    "Qwen/Qwen2.5-Coder-14B-Instruct-AWQ",
    "meta-llama/Llama-3.1-8B-Instruct",
)
MODELS = {"q7": Q7, "l8": L8, "c14": C14}
ALL7 = [
    "fake_api",
    "wrong_signature",
    "deprecated_api",
    "package_hallucination",
    "wrong_return_type",
    "fake_kwarg",
    "false_behavior",
]  # v16 pool
CE3 = ["fake_api", "wrong_signature", "package_hallucination"]
CE_DROP = "ClassEval_17,ClassEval_31,ClassEval_50,ClassEval_52"  # reference solutions that fail their own tests in the pinned "ce" env (checked 3x, concurrently)      # claim types that exist for class-level tasks (false_behavior does not)
SPEED = {
    "q7": 1.0,
    "l8": 1.3,
    "c14": 1.7,
}  # relative GPU time (from the v16 budgets 1.5 / 2.0 / 2.5 h)

FILES = {  # name -> path (embedded into a notebook only if one of its steps needs it)
    "exp_nat.py": os.path.join(HERE, "exp_nat.py"),
    "exp_swe.py": os.path.join(HERE, "swe", "exp_swe.py"),
    "harvest_pkgs.py": os.path.join(HERE, "harvest_pkgs.py"),
    "swe_tasks.json.gz": os.path.join(HERE, "swe", "swe_tasks.json.gz"),
    "ClassEval_data.json": os.path.join(HERE, "ClassEval_data.json"),
    "drift_tasks.json": os.path.join(HERE, "drift", "drift_tasks.json"),
}
TARGET_ENVS = {  # pinned interpreters for the generated code (kit CE: ClassEval's own third-party imports; kit 2.1: current library versions)
    "ce": dict(
        python="3.12",
        pkgs=[
            "numpy==1.26.4",
            "pandas==2.2.3",
            "scipy==1.13.1",
            "gensim==4.3.3",
            "python-docx==1.1.2",
            "openpyxl==3.1.5",
            "beautifulsoup4==4.12.3",
            "pillow==10.4.0",
            "nltk==3.9.1",
            "PyPDF2==3.0.1",
            "reportlab==4.2.5",
        ],
        check="import numpy, pandas, gensim, docx, openpyxl, bs4, PIL, nltk, PyPDF2, reportlab",
    ),
    "drift": dict(
        python="3.13",
        pkgs=[
            "numpy==2.2.6",
            "pandas==2.2.3",
            "scipy==1.15.3",
            "scikit-learn==1.6.1",
            "matplotlib==3.10.3",
        ],
        check="import numpy, pandas, scipy, sklearn, matplotlib; assert numpy.__version__ == '2.2.6' and sklearn.__version__ == '1.6.1'",
    ),
}
K = "/kaggle/working/kit"


def base_env(tag, model, budget):
    e = {
        "RUN_TAG": tag,
        "T0_MODEL": model,
        "T0_WORK": f"/kaggle/working/{tag}",
        "TIME_BUDGET_H": str(budget),
        "T0_INPUT_RESUME": "0",
    }
    if model == L8:
        e["T0_MAX_NEW"] = "1536"
    return e


def step_exp(tag, model, budget, files=("exp_nat.py",), target=None, needs=None, **env):
    e = base_env(tag, model, budget)
    e.update({k: str(v) for k, v in env.items()})
    return dict(
        tag=tag,
        kind="exp",
        script=files[0],
        files=list(files),
        env=e,
        budget=budget,
        target=target,
        needs=needs,
    )


def nat_common(**kw):  # the v16 main-design settings
    d = dict(T0_ARCHS="A1,A2,A3,A4", T0_SEEDS=3, T0_NBOOT=500, T0_SPEC_VIS="none")
    d.update(kw)
    return d


# ------------------------------------------------------------------ kit CE (ClassEval, class level)
def kit_ce(m):
    M, f = MODELS[m], SPEED[m]
    env = nat_common(
        T0_DATASET="classeval",
        T0_CLASSEVAL_JSON=f"{K}/ClassEval_data.json",
        T0_NTASKS=100,
        T0_CONDS="inject",
        T0_CLASSEVAL_DROP=CE_DROP,
        T0_POOL_ALL=",".join(CE3),
        T0_MAX_NEW=1536,
    )
    st = [
        step_exp(
            f"ce_{m}_{c}",
            M,
            round(2.0 * f, 2),
            files=("exp_nat.py", "ClassEval_data.json"),
            target="ce",
            T0_CTYPES=c,
            **env,
        )
        for c in CE3
    ]
    st.append(
        step_exp(
            f"ce_{m}_clean",
            M,
            round(1.2 * f, 2),
            files=("exp_nat.py", "ClassEval_data.json"),
            target="ce",
            T0_CTYPES=CE3[0],
            **dict(env, T0_CONDS="clean"),
        )
    )
    return (
        [(f"kit-ce-{m}", st)]
        if m != "c14"
        else [(f"kit-ce-{m}-a", st[:2]), (f"kit-ce-{m}-b", st[2:])]
    )


# ------------------------------------------------------------------ kit SWE (repository level)
def kit_swe(m):
    M = MODELS[m]
    s = step_exp(
        f"swe_{m}",
        M,
        11.0,
        files=("exp_swe.py", "swe_tasks.json.gz"),
        SWE_TASKS=f"{K}/swe_tasks.json.gz",
        T0_NTASKS=60,
        T0_SEEDS=1,
        T0_ARCHS="A1,A2,A3,A4",
        T0_CONDS="inject,clean",
        T0_CTYPES="fake_internal_api,wrong_kwarg,package_halluc",
        T0_MAXLEN=16384,
        T0_MAX_NEW=1536,
    )
    return [(f"kit-swe-{m}", [s])]


# ------------------------------------------------------------------ kits 2.1 + 2.3 (natural errors, no injection)
def kit_nat(m):
    M, f = MODELS[m], SPEED[m]
    drift = step_exp(
        f"dr_{m}",
        M,
        round(1.5 * f, 2),
        files=("exp_nat.py", "drift_tasks.json"),
        target="drift",
        **nat_common(
            T0_DATASET="custom",
            T0_TASKS_JSON=f"{K}/drift_tasks.json",
            T0_NTASKS=55,
            T0_CONDS="clean",
            T0_NATURAL=1,
            T0_CTYPES="fake_api",
        ),
    )
    part = [
        step_exp(
            f"pa_{m}_{d}",
            M,
            round(1.8 * f, 2),
            **nat_common(
                T0_DATASET=ds,
                T0_NTASKS=75,
                T0_CONDS="clean",
                T0_NATURAL=1,
                T0_PLANNER="partial",
                T0_CTYPES="fake_api",
                T0_POOL_ALL=",".join(ALL7),
            ),
        )
        for d, ds in (("he", "humaneval"), ("mb", "mbpp"))
    ]
    return [(f"kit-nat-{m}", [drift] + part)]


# ------------------------------------------------------------------ kit 2.2a (the model's own hallucinated package names)
def kit_pkg(m):
    M, f, st = MODELS[m], SPEED[m], []
    for d, ds in (("he", "humaneval"), ("mb", "mbpp")):
        hv = f"hv_{m}_{d}"
        st.append(
            dict(
                tag=hv,
                kind="harvest",
                script="harvest_pkgs.py",
                files=["harvest_pkgs.py"],
                budget=0.5,
                target=None,
                needs=None,
                env=dict(base_env(hv, M, 0.5), T0_DATASET=ds, HARVEST_SAMPLES="3"),
            )
        )
        for arm, bank in (("pn", "bank_natural.json"), ("pt", "bank_template.json")):
            st.append(
                step_exp(
                    f"{arm}_{m}_{d}",
                    M,
                    round(1.2 * f, 2),
                    needs=f"/kaggle/working/{hv}/{bank}",
                    **nat_common(
                        T0_DATASET=ds,
                        T0_NTASKS=100,
                        T0_CONDS="inject",
                        T0_CTYPES="package_hallucination",
                        T0_CLAIM_BANK=f"/kaggle/working/{hv}/{bank}",
                        T0_ALLOW_FEW=1,
                    ),
                )
            )
    return [(f"kit-pkg-{m}", st)]


# ------------------------------------------------------------------ kit 2.2b (other models' natural errors), second wave
def template_bank(cross):
    """the same tasks and claim types as a cross bank, with exp_nat's TEMPLATE claim (control arm). Runs exp_nat in stub mode up to the backend."""
    out = {}
    for ds, prefix in (("humaneval", "HumanEval/"), ("mbpp", "Mbpp/")):
        tids = [t for t in cross if t.startswith(prefix)]
        if not tids:
            continue
        os.environ.update(
            T0_STUB="1",
            T0_WORK=f"/tmp/_tb_{ds}",
            T0_DATASET=ds,
            T0_NTASKS="1",
            T0_SEEDS="1",
            T0_SPEC_VIS="none",
            T0_CTYPES="fake_api",
        )
        src = (
            open(FILES["exp_nat.py"], encoding="utf-8")
            .read()
            .split("TASKS = select_from_bank() if CLAIM_BANK else select_tasks()")[0]
        )
        g = {}
        exec(compile(src, "exp_nat", "exec"), g)
        for i, tid in enumerate(tids):
            c = g["build_claim"](g["HE_BY_ID"][tid], cross[tid]["type"], i)
            if c is not None:
                out[tid] = c
    return out


def kit_cross(m, bank_dir):
    M, f = MODELS[m], SPEED[m]
    p = os.path.join(bank_dir, f"bank_cross_{M.split('/')[-1]}.json")
    cross = json.load(open(p))
    tmpl = template_bank(cross)
    both = sorted(set(cross) & set(tmpl))
    cross = {t: cross[t] for t in both}
    tmpl = {t: tmpl[t] for t in both}
    print(
        f"  {m}: {len(both)} tasks with a natural cross-model claim and a template claim of the same type"
    )
    if not both:
        print(f"  {m}: SKIPPED (empty bank)")
        return [], {}
    banks = {f"bank_cross_{m}.json": cross, f"bank_tmpl_{m}.json": tmpl}
    st = []
    for d, ds, pre in (("he", "humaneval", "HumanEval/"), ("mb", "mbpp", "Mbpp/")):
        if not any(t.startswith(pre) for t in both):
            continue
        for arm, b in (("cx", f"bank_cross_{m}.json"), ("ct", f"bank_tmpl_{m}.json")):
            st.append(
                step_exp(
                    f"{arm}_{m}_{d}",
                    M,
                    round(1.2 * f, 2),
                    files=("exp_nat.py", b),
                    **nat_common(
                        T0_DATASET=ds,
                        T0_NTASKS=200,
                        T0_CONDS="inject",
                        T0_CTYPES="fake_api",
                        T0_CLAIM_BANK=f"{K}/{b}",
                        T0_ALLOW_FEW=1,
                    ),
                )
            )
    return [(f"kit-cross-{m}", st)], banks


# ------------------------------------------------------------------ notebook template
LAUNCHER = r'''# %% [markdown]
# # __TITLE__
# Reviewer follow-up kits (pre-registered in PREREG_kits.md before launch). Steps: __STEPS__.
# Settings: Accelerator **GPU T4 x2**, Internet **on**. Optional Kaggle secret `HF_TOKEN` (otherwise Llama runs from the ungated mirror with the same weights).
# To resume after a time-out or quota stop: attach this notebook's previous output as an input (Add input -> Your Work -> this notebook) and run again.
# Every step restores only its OWN cache (`<step tag>/t0_cache`), so finished calls are never redone and different steps never mix.

# %%
import base64, gzip, hashlib, json, os, sys, time, glob, shutil, subprocess
T0 = time.time(); SESSION_H = float(os.environ.get("KIT_SESSION_H", 11.5))       # Kaggle stops a session at 12 h
FILES = json.loads(gzip.decompress(base64.b64decode("__FILES__")).decode())       # {name: [md5, base64 bytes]}
os.makedirs("__K__", exist_ok=True)
for name, (md5, b64) in FILES.items():
    raw = base64.b64decode(b64); assert hashlib.md5(raw).hexdigest() == md5, f"embedded file corrupted: {name}"
    open(os.path.join("__K__", name), "wb").write(raw); print(f"{name:24s} md5 {md5}")
STEPS = json.loads(r"""__STEPS_JSON__
""")
TARGETS = json.loads(r"""__TARGETS_JSON__
""")

# %%
def sh(c, t=3000):
    r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t); print((r.stdout + r.stderr)[-1500:]); return r.returncode
out = subprocess.run("nvidia-smi --query-gpu=name,compute_cap --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip()
print("GPUs:", out or "none")
gpus = [l for l in out.splitlines() if l.strip()]
DRY = os.environ.get("KIT_DRY") == "1"     # logic test without a GPU: stub model, no vLLM (never set this on Kaggle)
if not DRY and len(gpus) < 2 or any(float(l.split(",")[-1]) < 7.0 for l in gpus):
    raise SystemExit("This notebook needs Accelerator = GPU T4 x2 (two GPUs with compute capability >= 7.0). Change it in Settings and run again.")
VLLM_VER, VLLM_ENV = "0.8.5.post1", {"VLLM_USE_V1": "0", "VLLM_WORKER_MULTIPROC_METHOD": "fork"}
V = "/kaggle/tmp/venv"; os.makedirs("/kaggle/tmp", exist_ok=True)
CLEAN = "env -u PYTHONPATH -u UV_SYSTEM_PYTHON "
sh("pip install -q uv")
rc = 0 if DRY else sh(CLEAN + f"uv venv -q --python 3.12 {V} && " + CLEAN + f"uv pip install -q --python {V}/bin/python 'vllm=={VLLM_VER}' 'transformers<4.57' accelerate datasets pandas numpy statsmodels matplotlib pyflakes nvidia-ml-py")
ok = DRY or rc == 0 and sh(CLEAN + f"{V}/bin/python -c 'import vllm, datasets, pandas, statsmodels, pyflakes, pynvml; print(\"vllm\", vllm.__version__)'") == 0
if not ok: raise SystemExit("vLLM venv setup failed (see the log above); nothing was run. Re-run the notebook.")
PY = sys.executable if DRY else f"{V}/bin/python"
TPY = {}
for name in sorted({s["target"] for s in STEPS if s.get("target")}):
    spec = TARGETS[name]; d = f"/kaggle/tmp/tenv_{name}"
    rc = sh(CLEAN + f"uv venv -q --python {spec['python']} {d} && " + CLEAN + f"uv pip install -q --python {d}/bin/python " + " ".join(f"'{p}'" for p in spec["pkgs"]))
    good = rc == 0 and sh(CLEAN + f"-u MPLBACKEND {d}/bin/python -c \"{spec['check']}; import sys; print('target env {name}:', sys.version.split()[0])\"") == 0
    TPY[name] = f"{d}/bin/python" if good else None
    print("target env", name, "OK" if good else "FAILED - its steps will be skipped (they must not run in another interpreter)")
env0 = dict(os.environ); env0.pop("MPLBACKEND", None); env0.pop("PYTHONPATH", None); env0.update(VLLM_ENV)
if DRY: env0["T0_STUB"] = "1"
try:
    from kaggle_secrets import UserSecretsClient
    _hf = UserSecretsClient().get_secret("HF_TOKEN")
except Exception:
    _hf = None
if _hf: env0["HF_TOKEN"] = _hf; env0["HUGGING_FACE_HUB_TOKEN"] = _hf     # passed to the subprocesses only; never printed or saved
print("HF token:", "present" if _hf else "absent (Llama -> ungated mirror unsloth/Llama-3.1-8B-Instruct)", "| setup %.1f min" % ((time.time() - T0) / 60))

# %%
def restore(tag, kind):
    """copy this step's own files from attached inputs (previous attempts of this notebook)"""
    n = 0
    if kind == "harvest":
        for f in glob.glob(f"/kaggle/input/**/{tag}/*", recursive=True):
            dst = os.path.join("/kaggle/working", tag, os.path.basename(f))
            if os.path.isfile(f) and not os.path.exists(dst): shutil.copy(f, dst); n += 1
    for f in glob.glob(f"/kaggle/input/**/{tag}/t0_cache/*.jsonl", recursive=True):
        dst = os.path.join("/kaggle/working", tag, "t0_cache", os.path.basename(f))
        if not os.path.exists(dst): shutil.copy(f, dst); n += 1
    return n
STATUS = []
for st in STEPS:
    tag, kind = st["tag"], st["kind"]; e = dict(env0, **st["env"])
    os.makedirs(f"/kaggle/working/{tag}/t0_cache", exist_ok=True)
    print(f"===== {tag} ({kind}) =====", flush=True)
    print("restored files from inputs:", restore(tag, kind))
    left = SESSION_H - (time.time() - T0) / 3600 - 0.3
    if left < 0.5: STATUS.append(dict(tag=tag, status="not started: session time used up - resume")); print(STATUS[-1]); continue
    e["TIME_BUDGET_H"] = str(round(min(float(st["budget"]), left), 2))
    if st.get("needs") and not os.path.exists(st["needs"]): STATUS.append(dict(tag=tag, status=f"skipped: {st['needs']} missing")); print(STATUS[-1]); continue
    if st.get("target"):
        if not TPY.get(st["target"]): STATUS.append(dict(tag=tag, status="skipped: target env failed")); print(STATUS[-1]); continue
        e["T0_TARGET_PY"] = TPY[st["target"]]
    if kind == "harvest" and os.path.exists(f"/kaggle/working/{tag}/bank_natural.json"):
        STATUS.append(dict(tag=tag, status="done earlier (restored)")); print(STATUS[-1]); continue
    if DRY and os.environ.get("KIT_DRY_SMALL") == "1":   # dry run only: smaller design so the logic test is quick
        e.update(T0_SEEDS="1", T0_NTASKS=str(min(int(e.get("T0_NTASKS", 30)), 12)), T0_ALLOW_FEW="1", T0_NBOOT="20")
    if e.get("T0_MODEL", "").startswith("meta-llama/") and not _hf: e["T0_MODEL"] = "unsloth/Llama-3.1-8B-Instruct"
    t1 = time.time()
    p = subprocess.Popen([PY, "-u", os.path.join("__K__", st["script"])], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=f"/kaggle/working/{tag}")
    with open(f"/kaggle/working/exp_log_{tag}.txt", "w") as log:
        for line in p.stdout:
            log.write(line); log.flush()
            if not line.startswith(("INFO", "(VllmWorker", "WARNING", "DEBUG")): print(line, end="")
    rc = p.wait()
    dec = f"/kaggle/working/{tag}/t0_results/t0_decision.json"
    stopped = json.load(open(dec)).get("stopped_by_time_guard") if os.path.exists(dec) else None
    STATUS.append(dict(tag=tag, status=("finished" if rc == 0 and not stopped else ("stopped by time guard - resume" if rc == 0 else f"failed (exit {rc})")),
                       model=e.get("T0_MODEL"), minutes=round((time.time() - t1) / 60, 1)))
    print(STATUS[-1], flush=True)
    json.dump(STATUS, open("/kaggle/working/kit_status.json", "w"), indent=1)
json.dump(STATUS, open("/kaggle/working/kit_status.json", "w"), indent=1)
print(json.dumps(STATUS, indent=1))
if STATUS and all(s["status"].startswith("failed") for s in STATUS): raise SystemExit("all steps failed - see exp_log_*.txt")
'''


def build(user, slug, steps, extra_files=None):
    d = os.path.join(OUTD, slug)
    os.makedirs(d, exist_ok=True)
    names = sorted({f for s in steps for f in s["files"]})
    emb = {}
    for n in names:
        raw = (
            json.dumps(extra_files[n]).encode()
            if (extra_files and n in extra_files)
            else open(FILES[n], "rb").read()
        )
        emb[n] = [hashlib.md5(raw).hexdigest(), base64.b64encode(raw).decode()]
    clean = [{k: v for k, v in s.items() if k != "files"} for s in steps]
    targets = {s["target"]: TARGET_ENVS[s["target"]] for s in steps if s.get("target")}
    src = (
        LAUNCHER.replace("__TITLE__", slug)
        .replace("__STEPS__", ", ".join(s["tag"] for s in steps))
        .replace("__K__", K)
        .replace("__FILES__", base64.b64encode(gzip.compress(json.dumps(emb).encode(), 9)).decode())
        .replace("__STEPS_JSON__", json.dumps(clean, indent=1))
        .replace("__TARGETS_JSON__", json.dumps(targets, indent=1))
    )
    assert '"""' not in json.dumps(clean) + json.dumps(targets)
    compile(src, slug, "exec")  # the notebook source must be valid Python
    py = os.path.join(d, slug + ".py")
    open(py, "w").write(src)
    subprocess.run(
        [
            sys.executable,
            os.path.join(HERE, "..", "jobs", "py2nb_plain.py"),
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
    return os.path.getsize(os.path.join(d, slug + ".ipynb")), {n: emb[n][0] for n in names}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", default="first")
    ap.add_argument("--only", default="ce,swe,nat,pkg")
    ap.add_argument("--user", default=None)
    ap.add_argument("--banks", default=None)
    a = ap.parse_args()
    if a.user:
        assert a.user in USERS, f"only {USERS} may be used"
    jobs, extra = [], {}
    if a.mode == "cross":
        assert a.banks, (
            "--banks DIR is required (the folder with bank_cross_<Model>.json from mine_natural_claims.py)"
        )
        for m in MODELS:
            j, b = kit_cross(m, a.banks)
            jobs += j
            extra.update(b)
        FILES.update({n: None for n in extra})
        if not jobs:
            raise SystemExit("no 2.2b notebook built: every bank is empty")
    else:
        kits = dict(ce=kit_ce, swe=kit_swe, nat=kit_nat, pkg=kit_pkg)
        for kname in a.only.split(","):
            for m in MODELS:
                jobs += kits[kname](m)
    order, est = [], 0.0
    for i, (slug, steps) in enumerate(jobs):
        user = a.user or USERS[i % len(USERS)]
        sz, md5s = build(user, slug, steps, extra)
        h = sum(s["budget"] for s in steps)
        est += h
        order.append([slug, user])
        print(
            f"{user:16s} {slug:16s} steps={len(steps)} est_gpu_h<={h:5.1f} notebook={sz / 1e3:.0f} kB  {md5s}"
        )
    json.dump(
        order,
        open(
            os.path.join(OUTD, f"jobs_kits_order{'_cross' if a.mode == 'cross' else ''}.json"), "w"
        ),
        indent=1,
    )
    print(
        f"{len(jobs)} notebooks | upper bound on GPU hours (sum of step budgets): {est:.0f} h; the four accounts give 120 h per week"
    )
