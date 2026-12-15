"""Prepare benchmark inputs for the historical notebook workflow."""

import base64
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
user = sys.argv[1]
slug = "t0v18-bcb-prep"
prep = base64.b64encode(open(os.path.join(HERE, "bcb_prepare.py"), "rb").read()).decode()
S = f'''# %% [markdown]
# # BigCodeBench-Hard: frozen, validated subset for the hand-off experiment (CPU only, internet on)
# %%
import base64, os, subprocess, sys, json
os.makedirs("/kaggle/tmp", exist_ok=True)
open("/kaggle/working/bcb_prepare.py", "wb").write(base64.b64decode("{prep}"))
CLEAN = "env -u PYTHONPATH -u UV_SYSTEM_PYTHON "
def sh(c, t=1800):
    r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t); print((r.stdout + r.stderr)[-2500:]); return r.returncode
sh("pip install -q uv")
V = "/kaggle/tmp/venv"
assert sh(CLEAN + f"uv venv -q --python 3.12 {{V}} && " + CLEAN + f"uv pip install -q --python {{V}}/bin/python datasets pandas numpy statsmodels matplotlib pyflakes") == 0
# %%
env = dict(os.environ); env.pop("PYTHONPATH", None)
r = subprocess.run([f"{{V}}/bin/python", "-u", "/kaggle/working/bcb_prepare.py", "/kaggle/working"], env=env, capture_output=True, text=True, timeout=7000)
print(r.stdout[-6000:]); print(r.stderr[-2000:])
assert r.returncode == 0
print(json.load(open("/kaggle/working/bcb_prepare_report.json"))["n_kept"], "tasks kept")
'''
d = os.path.join(HERE, "jobs", slug)
os.makedirs(d, exist_ok=True)
py = os.path.join(d, slug + ".py")
open(py, "w").write(S)
subprocess.run(
    [sys.executable, os.path.join(ROOT, "py2nb_plain.py"), py, os.path.join(d, slug + ".ipynb")],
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
    "enable_gpu": False,
    "enable_tpu": False,
    "enable_internet": True,
    "dataset_sources": [],
    "competition_sources": [],
    "kernel_sources": [],
    "model_sources": [],
}
json.dump(meta, open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
print("built", d)
