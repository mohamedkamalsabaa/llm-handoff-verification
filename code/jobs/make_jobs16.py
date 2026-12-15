"""Prepare notebook jobs for the balanced design with seven claim types on 150 tasks (v16).

The builder embeds the unchanged v16 source for traceability.
"""

import hashlib
import os
from pathlib import Path
from zipfile import ZipFile

import make_jobs as mj

HERE = mj.HERE

# The embedded program must retain its historical byte sequence and digest.
with ZipFile(Path(__file__).resolve().parents[2] / "provenance" / "originals.zip") as archive:
    mj.EXP = archive.read("code/harness/exp_t0v16.py")
mj.MD5 = hashlib.md5(mj.EXP).hexdigest()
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


def run(tag, model, ds, claim, budget):
    """Define one balanced cell. The common pool keeps all seven claims paired by task."""
    e = mj.run(tag, model, ds, "A1,A2,A3,A4", claim, budget=budget)
    e.update(
        T0_NTASKS="75",
        T0_SEEDS="3",
        T0_CONDS="inject",
        T0_NBOOT="500",
        T0_POOL_ALL=",".join(ALL7),
    )
    if model == L8:
        e["T0_MAX_NEW"] = "1536"
    return e


def claim_cells(m, t, ds, claims, budget):
    d = "he" if ds == "humaneval" else "mb"
    return [run(f"b_{t}_{d}_{c}", m, ds, c, budget) for c in claims]


JOBS = {
    ("acct1", "t0v16-q7-he"): claim_cells(Q7, "q7", "humaneval", ALL7, 1.5),
    ("acct2", "t0v16-q7-mb"): claim_cells(Q7, "q7", "mbpp", ALL7, 1.5),
    ("acct3", "t0v16-l8-he"): claim_cells(L8, "l8", "humaneval", ALL7, 2.0),
    ("acct4", "t0v16-l8-mb"): claim_cells(L8, "l8", "mbpp", ALL7, 2.0),
    ("acct1", "t0v16-c14-he-a"): claim_cells(C14, "c14", "humaneval", ALL7[:4], 2.5),
    ("acct2", "t0v16-c14-he-b"): claim_cells(C14, "c14", "humaneval", ALL7[4:], 2.5),
    ("acct3", "t0v16-c14-mb-a"): claim_cells(C14, "c14", "mbpp", ALL7[:4], 2.5),
    ("acct4", "t0v16-c14-mb-b"): claim_cells(C14, "c14", "mbpp", ALL7[4:], 2.5),
}
if __name__ == "__main__":
    print("exp16 md5:", mj.MD5)
    for (u, slug), runs in JOBS.items():
        d, sz = mj.build(u, slug, runs)
        print(f"{u:16s} {slug:16s} runs={len(runs)} notebook={sz / 1e3:.0f} kB")
