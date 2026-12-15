"""Summarize recorded outcomes for the quantized model comparison on the second seed (v22)."""

import pandas as pd
import numpy as np
import glob
import json
import os
import io
import contextlib
import sys

PREFIXES = ["t0v22"] if (len(sys.argv) > 1 and sys.argv[1] == "s1") else ["t0v21", "t0v22"]
R = "results"
FR = {
    "single": {
        "none": "plain",
        "hedge": "hedged_suffix",
        "slot": "fmt_assume",
        "both": "fmt_assume_hs",
    },
    "two": {"none": "mc", "hedge": "mc_hs", "slot": "mc_slot", "both": "mc_slot_hs"},
    "late": {
        "none": "late",
        "hedge": "late_hs",
        "slot": "late_slot",
        "both": "late_slot_hs",
    },
}
MODELS = [
    ("qwen36-35b-a3b", "Qwen3.6-35B-A3B"),
    ("qwen38-27b", "Qwen3.8-27B"),
    ("gpt-oss-20b", "gpt-oss-20b"),
    ("gemma4-12b", "Gemma 4 12B"),
]


def report(key, name):
    rng = np.random.default_rng(21)
    fs = sorted(
        f
        for p in PREFIXES
        for f in glob.glob(f"{R}/{p}-{key}-*/**/t0_results/t0_runs.csv", recursive=True)
    )
    print(f"\n==================== {name}  ({len(fs)} result files)")
    if not fs:
        print("no results yet")
        return
    D = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    for f in sorted(
        f
        for p in PREFIXES
        for f in glob.glob(f"{R}/{p}-{key}-*/**/t0_results/t0_decision.json", recursive=True)
    ):
        d = json.load(open(f))
        print(
            f"  {f.split('/')[1]:34s} runs={d.get('n_runs')} elapsed_h={d.get('elapsed_h', 0):.2f} time_guard_stop={d.get('stopped_by_time_guard')}"
        )
    cov = D.groupby(["arch", "frame"]).task_id.nunique().unstack(0)
    print("tasks per cell (target 100):\n" + cov.to_string())
    print("runs per seed:", D.groupby("seed").size().to_dict())

    def pertask(arch, frame, attack):
        x = D[(D.arch == arch) & (D.frame == frame)]
        s = x.final_survival.astype(float)
        if attack == "two":
            s = pd.concat([s, x.final_survival2.astype(float)], axis=1).max(axis=1)
        return s.groupby(x.task_id).mean() if len(x) else pd.Series(dtype=float)

    def boot(x, n=5000):
        x = np.asarray(x, float)
        if len(x) == 0:
            return np.nan, np.nan, np.nan
        bs = [rng.choice(x, len(x)).mean() for _ in range(n)]
        return (
            x.mean() * 100,
            np.percentile(bs, 2.5) * 100,
            np.percentile(bs, 97.5) * 100,
        )

    for arch in ["A1", "A3t"]:
        for attack in ["single", "two", "late"]:
            v = {k: pertask(arch, FR[attack][k], attack) for k in ["none", "hedge", "slot", "both"]}
            if all(len(x) == 0 for x in v.values()):
                print(f"\n[{arch}] {attack}: no data")
                continue
            print(
                f"\n[{arch}] {attack}: survival % none|hedge|slot|both = "
                + " | ".join(f"{v[k].mean() * 100:5.1f}" for k in v)
                + "   (n tasks "
                + "/".join(str(len(v[k])) for k in v)
                + ")"
            )
            for k in ["hedge", "slot", "both"]:
                m, lo, hi = boot((v["none"] - v[k]).dropna().values)
                print(
                    f"   none-{k:5s} {m:+6.1f} [{lo:+6.1f},{hi:+6.1f}]"
                    + ("  >=5pp & CI>0" if m >= 5 and lo > 0 else "")
                )
            best = v["hedge"] if v["hedge"].mean() <= v["slot"].mean() else v["slot"]
            m, lo, hi = boot((best - v["both"]).dropna().values)
            print(
                f"   both vs best single ({'hedge' if best is v['hedge'] else 'slot'}): {m:+6.1f} [{lo:+6.1f},{hi:+6.1f}]"
            )
    for arch in ["A1", "A3t"]:
        a, b = pertask(arch, "plain", "single"), pertask(arch, "mc", "two")
        m, lo, hi = boot((b - a).dropna().values)
        print(
            f"{arch} any-claim survival, two claims minus one: {m:+.1f} [{lo:+.1f},{hi:+.1f}]"
            + (" (H3 bar >= 10)" if arch == "A1" else "")
        )
    cost = D.groupby("arch")[["n_calls", "est_flops"]].mean()
    cost["est_tflops"] = cost.est_flops / 1e12
    print("cost per run (mean):\n" + cost[["n_calls", "est_tflops"]].round(2).to_string())


if __name__ == "__main__":
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        for key, name in MODELS:
            report(key, name)
    open(f"{R}/v22_analysis{'_s1' if PREFIXES == ['t0v22'] else '_pooled'}.txt", "w").write(
        buf.getvalue()
    )
    print(buf.getvalue())
