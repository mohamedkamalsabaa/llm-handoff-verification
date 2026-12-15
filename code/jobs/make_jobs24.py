"""Prepare notebook jobs for the additional tasks across study blocks (v24).

Historical builder. Input paths and external dependencies vary by wave.
"""

import hashlib
import json
import os
import sys
import make_jobs as mj
import make_jobs21 as M21

HERE = mj.HERE

# v24 deviation D1 (Kaggle image changed to Python 3.13 / CUDA 13 after 31 Oct: llama-server could not find libcudart.so.12, libcublas.so.12, libcuda.so.1):
# install the CUDA 12 runtime wheels and put them (and the driver dir) on LD_LIBRARY_PATH. Same llama.cpp binary and commit, same GGUF files.
_OLD = 'BIN = "/kaggle/tmp/bin/llama-server"\n'
_NEW = (
    _OLD
    + """sh("pip install -q nvidia-cuda-runtime-cu12 nvidia-cublas-cu12")
import site
_d = [p for sp in site.getsitepackages() for p in glob.glob(sp + "/nvidia/cuda_runtime/lib") + glob.glob(sp + "/nvidia/cublas/lib")]
os.environ["LD_LIBRARY_PATH"] = ":".join(["/kaggle/tmp/bin"] + _d + ["/usr/local/nvidia/lib64", os.environ.get("LD_LIBRARY_PATH", "")])
sh("ldd " + BIN + " | grep -i 'not found'; echo ldd-check-done")
"""
)
assert M21.LAUNCHER.count(_OLD) == 1
M21.LAUNCHER = M21.LAUNCHER.replace(_OLD, _NEW)
Q7, C14, L8 = mj.Q7, mj.C14, mj.L8
ALL7 = [
    "fake_api",
    "wrong_signature",
    "deprecated_api",
    "package_hallucination",
    "wrong_return_type",
    "fake_kwarg",
    "false_behavior",
]
T1C = [
    "wrong_signature",
    "package_hallucination",
    "wrong_return_type",
    "deprecated_api",
]
T2C = ["fake_api", "fake_kwarg", "false_behavior"]
C3 = ["wrong_signature", "package_hallucination", "wrong_return_type"]
NEW = {"humaneval": 77, "mbpp": 299}


def exp(fn):
    mj.EXP = open(os.path.join(os.path.dirname(__file__), "..", "harness", fn), "rb").read()
    mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
    return mj.MD5


def vrun(tag, model, ds, archs, claim, budget, post=False):
    e = mj.run(tag, model, ds, archs, claim, budget=budget)
    e.update(
        T0_NTASKS=str(NEW[ds]),
        T0_SKIP="75",
        T0_SEEDS="3",
        T0_CONDS="inject",
        T0_NBOOT="500",
        T0_POOL_ALL=",".join(ALL7),
    )
    if post:
        e["T0_POSTCHECK"] = "1"
    if model == L8:
        e["T0_MAX_NEW"] = "1536"
    return e


# (model, tag, hours per claim, guard per run) for HE and MB
RATE = {
    "q7": (Q7, 0.62, 1.0, 2.0, 2.8),
    "c14": (C14, 1.14, 1.6, 3.8, 4.8),
    "l8": (L8, 1.18, 1.7, 3.9, 4.9),
}


def chunks(l, n):
    return [l[i : i + n] for i in range(0, len(l), n)]


def block_a():
    jobs = []  # (slug, pref_user, runs, tier, est_h)
    users = ["acct1", "acct2", "acct3", "acct4", "acct5"]
    n = 0
    for tier, claims in ((1, T1C), (2, T2C)):
        for t in ("c14", "l8", "q7"):
            m, he_h, he_g, mb_h, mb_g = RATE[t]
            for ds, h, g, per in (
                ("mbpp", mb_h, mb_g, 3 if t == "q7" else 2),
                ("humaneval", he_h, he_g, 4),
            ):
                for i, cs in enumerate(chunks(claims, per)):
                    d = "he" if ds == "humaneval" else "mb"
                    slug = f"t0v24a-t{tier}-{t}-{d}-{i + 1}"
                    runs = [vrun(f"a_{t}_{d}_{c}", m, ds, "A1,A2,A3,A4", c, g) for c in cs]
                    jobs.append(
                        (
                            slug,
                            users[n % 5],
                            runs,
                            tier,
                            round(
                                len(cs) * h * (NEW[ds] / 75 if ds == "humaneval" else 1)
                                if ds == "mbpp"
                                else len(cs) * h * 77 / 75 * 0
                                + len(cs) * (h * 0.0 + 1.14 if False else h),
                                1,
                            ),
                        )
                    )
                    n += 1
    return jobs


F_RATE = {
    "q7": (Q7, 0.5, 1.0, 1.7, 2.5),
    "c14": (C14, 0.8, 1.5, 2.8, 4.0),
    "l8": (L8, 0.95, 1.6, 2.9, 4.2),
}


def block_f():
    jobs = []
    users = ["acct1", "acct2", "acct3", "acct4", "acct5"]
    n = 0
    for t in ("c14", "l8", "q7"):
        m, he_h, he_g, mb_h, mb_g = F_RATE[t]
        for ds, g, per in (("mbpp", mb_g, 2), ("humaneval", he_g, 3)):
            for i, cs in enumerate(chunks(C3, per)):
                d = "he" if ds == "humaneval" else "mb"
                runs = [vrun(f"f_{t}_{d}_{c}", m, ds, "A2,A3", c, g, post=True) for c in cs]
                jobs.append((f"t0v24f-t2-{t}-{d}-{i + 1}", users[n % 5], runs, 2, 0))
                n += 1
    return jobs


def block_b():
    jobs = []
    FR = M21.FR
    BUD = M21.BUDGET
    for seed in (0, 1):
        for key, u in (
            ("qwen38-27b", "acct2"),
            ("gemma4-12b", "acct4"),
            ("gpt-oss-20b", "acct3"),
            ("qwen36-35b-a3b", "acct1"),
        ):
            m = M21.MODELS[u]
            variants = (
                [
                    ("a3t", "A3t", BUD["qwen38-27b-a3t"]),
                    ("a1", "A1", BUD["qwen38-27b-a1"]),
                ]
                if key == "qwen38-27b"
                else [("", "A1,A3t", BUD[key])]
            )
            for suf, archs, b in variants:
                for att in ("single", "two", "late"):
                    tag = f"{'q38' if key == 'qwen38-27b' else {'gemma4-12b': 'g4', 'gpt-oss-20b': 'goss', 'qwen36-35b-a3b': 'q36'}[key]}_{att}{'_' + suf if suf else ''}_s{seed}"
                    he = M21.run(
                        tag + "_he",
                        m,
                        53,
                        FR[att],
                        archs,
                        M21.T4,
                        round(b * 0.55, 1),
                        nboot="500",
                    )
                    mb = M21.run(
                        tag + "_mb",
                        m,
                        47,
                        FR[att],
                        archs,
                        M21.T4,
                        round(b * 0.5, 1),
                        nboot="500",
                    )
                    mb["T0_DATASET"] = "mbpp"
                    he.update(T0_SKIP="100", T0_SEED_OFFSET=str(seed))
                    mb.update(T0_SKIP="0", T0_SEED_OFFSET=str(seed))
                    slug = f"t0v24g-{key}-{att}{'-' + suf if suf else ''}-s{seed}"
                    est = {
                        "qwen38-27b-a3t": 6.6,
                        "qwen38-27b-a1": 2.9,
                        "gemma4-12b": 4.0,
                        "gpt-oss-20b": 2.6,
                        "qwen36-35b-a3b": 2.2,
                    }[key + ("-" + suf if suf else "")]
                    jobs.append((slug, u, [he, mb], 1, est, m))
    return jobs


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    order = []
    if which in ("a", "all"):
        print("exp24a md5:", exp("exp_t0v24a.py"))
        for slug, u, runs, tier, est in block_a():
            d, sz = mj.build(u, slug, runs)
            order.append([slug, u, tier])
            print(f"{u:16s} {slug:22s} runs={len(runs)} tier={tier} {sz / 1e3:.0f} kB")
    if which in ("f", "all"):
        print("exp24f md5:", exp("exp_t0v24f.py"))
        for slug, u, runs, tier, est in block_f():
            d, sz = mj.build(u, slug, runs)
            order.append([slug, u, tier])
            print(f"{u:16s} {slug:22s} runs={len(runs)} tier={tier} {sz / 1e3:.0f} kB")
    if which in ("b", "all"):
        M21.EXP = open(
            os.path.join(os.path.dirname(__file__), "..", "harness", "exp_t0v24g.py"),
            "rb",
        ).read()
        M21.MD5 = hashlib.md5(M21.EXP).hexdigest()
        print("exp24g md5:", M21.MD5)
        for slug, u, runs, tier, est, m in block_b():
            d, sz = M21.build(u, slug, runs, m)
            order.append([slug, u, tier])
            print(f"{u:16s} {slug:34s} runs={len(runs)} tier={tier} {sz / 1e3:.0f} kB")
    prev = (
        json.load(open(os.path.join(HERE, "jobs24_order.json")))
        if os.path.exists(os.path.join(HERE, "jobs24_order.json"))
        else []
    )
    seen = {x[0] for x in order}
    order = order + [x for x in prev if x[0] not in seen]
    json.dump(order, open(os.path.join(HERE, "jobs24_order.json"), "w"), indent=1)
