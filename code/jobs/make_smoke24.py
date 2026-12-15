"""Assemble the preliminary v24 notebook for a configuration check."""

import hashlib
import os
import json
import make_jobs as mj
import make_jobs21 as M21
import make_jobs24 as M24

M21 = M24.M21
HERE = mj.HERE
M24.exp("exp_t0v24a.py")
r = M24.vrun("smoke_q7_he", mj.Q7, "humaneval", "A1,A3", "wrong_signature", 0.5)
r.update(T0_NTASKS="4", T0_SEEDS="1", T0_NBOOT="50")
r2 = M24.vrun("smoke_q7_mb", mj.Q7, "mbpp", "A1,A3", "package_hallucination", 0.5)
r2.update(T0_NTASKS="4", T0_SEEDS="1", T0_NBOOT="50")
d, sz = mj.build("acct1", "t0v24-smoke-vllm", [r, r2])
print("vllm smoke", sz)
M21.EXP = open(os.path.join(HERE, "exp_t0v24g.py"), "rb").read()
M21.MD5 = hashlib.md5(M21.EXP).hexdigest()
m = M21.MODELS["acct3"]
he = M21.run("smoke_goss_he", m, 3, "plain,hedged_suffix", "A1,A3t", M21.T4, 0.6, nboot="50")
he.update(T0_SKIP="100", T0_SEED_OFFSET="1")
mb = M21.run("smoke_goss_mb", m, 3, "plain,hedged_suffix", "A1,A3t", M21.T4, 0.6, nboot="50")
mb.update(T0_DATASET="mbpp", T0_SKIP="0", T0_SEED_OFFSET="1")
d, sz = M21.build("acct5", "t0v24-smoke-gguf", [he, mb], m)
print("gguf smoke", sz)
