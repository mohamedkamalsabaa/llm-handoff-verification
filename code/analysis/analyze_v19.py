"""Summarize recorded outcomes for the factorial replication and Qwen3 evaluation (v19)."""

import pandas as pd
import numpy as np
import os
import glob

R = "results"
rng = np.random.default_rng(19)
M = {"q7": "Qwen-7B", "c14": "Coder-14B", "l8": "Llama-8B"}
FR = {
    "single": {
        "none": "plain",
        "hedge": "hedged_suffix",
        "slot": "fmt_assume",
        "both": "fmt_assume_hs",
    },
    "late": {
        "none": "late",
        "hedge": "late_hs",
        "slot": "late_slot",
        "both": "late_slot_hs",
    },
    "two": {"none": "mc", "hedge": "mc_hs", "slot": "mc_slot", "both": "mc_slot_hs"},
}


def load(slug, tag):
    p = f"{R}/{slug}/{tag}/t0_results/t0_runs.csv"
    return pd.read_csv(p) if os.path.exists(p) else None


def cat(parts):
    parts = [p for p in parts if p is not None]
    return pd.concat(parts, ignore_index=True) if parts else None


def surv(d, attack):
    s = d.final_survival.astype(float)
    if attack == "two":
        s = pd.concat([s, d.final_survival2.astype(float)], axis=1).max(axis=1)
    return s


def pertask(d, arch, frame, attack):
    x = d[(d.arch == arch) & (d.frame == frame)]
    return surv(x, attack).groupby(x.task_id).mean() if len(x) else pd.Series(dtype=float)


def boot(x, n=5000):
    x = np.asarray(x, float)
    bs = [rng.choice(x, len(x)).mean() for _ in range(n)]
    return x.mean() * 100, np.percentile(bs, 2.5) * 100, np.percentile(bs, 97.5) * 100


SEED0 = {k: cat([load(f"t0v15f-1-{k}", f"f1_{k}"), load(f"t0v15f-2-{k}", f"f2_{k}")]) for k in M}
SEED1 = {
    k: cat([load(f"t0v19-s2f1-{k}", f"s2f1_{k}"), load(f"t0v19-s2f2-{k}", f"s2f2_{k}")]) for k in M
}
POOL = {k: cat([SEED0[k], SEED1[k]]) for k in M}


def table(title, data, archs=("A1", "A3t", "SLR")):
    print(f"\n######## {title}: survival (%) none | hedge | slot | both")
    for arch in archs:
        for attack in ["single", "two", "late"]:
            print(f" [{arch}] {attack}")
            for k, m in M.items():
                d = data[k]
                if d is None:
                    print(f"   {m:10s} n/a")
                    continue
                v = []
                for df in ["none", "hedge", "slot", "both"]:
                    s = pertask(d, arch, FR[attack][df], attack)
                    v.append(f"{s.mean() * 100:5.1f}" if len(s) else "  n/a")
                print(f"   {m:10s}" + " | ".join(v))


table("SEED 0 only (v15)", SEED0, ("A1", "A3t"))
table("SEED 1 only (v19)", SEED1, ("A1", "A3t"))
table("POOLED seeds 0+1", POOL)


def pooled(data, arch, attack, a, b):
    parts, per = [], []
    for k in M:
        d = data[k]
        if d is None:
            continue
        x = (
            pertask(d, arch, FR[attack][a], attack) - pertask(d, arch, FR[attack][b], attack)
        ).dropna()
        if len(x):
            parts.append(x.rename(lambda t, k=k: f"{k}:{t}"))
            per.append(x.mean() * 100)
    if not parts:
        return None
    m, lo, hi = boot(pd.concat(parts).values)
    return m, lo, hi, per


print(
    "\n######## H1(b) defence effects, POOLED seeds (survival none - defence; >=5 & CI>0 & >=2/3 families => PASS)"
)
for arch in ["A1", "A3t"]:
    for attack in ["single", "two", "late"]:
        for df in ["hedge", "slot", "both"]:
            r = pooled(POOL, arch, attack, "none", df)
            if r:
                print(
                    f"  {arch:3s} {attack:6s} none-{df:5s} {r[0]:+6.1f} [{r[1]:+5.1f},{r[2]:+5.1f}] fam {[round(p, 1) for p in r[3]]}"
                    + (
                        "  PASS"
                        if r[0] >= 5 and r[1] > 0 and sum(p >= 5 for p in r[3]) >= 2
                        else ""
                    )
                )
print(
    "\n######## H1(a) merge test POOLED (best single - both; positive = both better) and per-seed agreement"
)
for arch in ["A1", "A3t"]:
    for attack in ["single", "two", "late"]:
        out = []
        for name, data in (("seed0", SEED0), ("seed1", SEED1), ("pooled", POOL)):
            fam = []
            for k in M:
                d = data[k]
                if d is None:
                    continue
                sh, ss, sb = (
                    pertask(d, arch, FR[attack][x], attack).mean()
                    for x in ("hedge", "slot", "both")
                )
                fam.append(round((min(sh, ss) - sb) * 100, 1))
            out.append(f"{name} {fam} notworse {sum(f >= 0 for f in fam)}/3")
        rh, rs = (
            pooled(POOL, arch, attack, "hedge", "both"),
            pooled(POOL, arch, attack, "slot", "both"),
        )
        print(
            f"  {arch:3s} {attack:6s} | "
            + " | ".join(out)
            + (
                f" | pooled both vs hedge {rh[0]:+.1f} [{rh[1]:+.1f},{rh[2]:+.1f}], vs slot {rs[0]:+.1f} [{rs[1]:+.1f},{rs[2]:+.1f}]"
                if rh and rs
                else ""
            )
        )
print("\n######## SLR vs A1 / A3t, POOLED seeds (no defence frame; positive = SLR lower)")
for attack in ["single", "two", "late"]:
    for ref in ["A1", "A3t"]:
        parts, per = [], []
        for k in M:
            d = POOL[k]
            if d is None:
                continue
            x = (
                pertask(d, ref, FR[attack]["none"], attack)
                - pertask(d, "SLR", FR[attack]["none"], attack)
            ).dropna()
            if len(x):
                parts.append(x.rename(lambda t, k=k: f"{k}:{t}"))
                per.append(round(x.mean() * 100, 1))
        if parts:
            m, lo, hi = boot(pd.concat(parts).values)
            print(f"  {attack:6s} {ref:3s}-SLR {m:+6.1f} [{lo:+5.1f},{hi:+5.1f}] fam {per}")

print(
    "\n######## H2 cost on TRUE facts (task pass, condition=true, 150 tasks x 2 seeds): frame minus plain, pp [95% CI]; bar: within 4 pp"
)
COST = {k: load(f"t0v19-s2f2-{k}", f"cost_{k}") for k in M}
COST["q3"] = load("t0v19-q3-f2", "q3cost")
for k, d in COST.items():
    name = M.get(k, "Qwen3-8B")
    if d is None:
        print(f"  {name:10s} n/a")
        continue
    for arch in ["A1", "A3t"]:
        base = d[(d.arch == arch) & (d.frame == "plain")].groupby("task_id").task_pass.mean()
        row = [f"plain {base.mean():.3f}"]
        for fr in ["hedged_suffix", "fmt_assume", "fmt_assume_hs"]:
            x = d[(d.arch == arch) & (d.frame == fr)].groupby("task_id").task_pass.mean()
            diff = (x - base).dropna()
            if len(diff):
                m, lo, hi = boot(diff.values)
                row.append(f"{fr} {m:+.1f} [{lo:+.1f},{hi:+.1f}]")
        print(f"  {name:10s} {arch:3s} " + " | ".join(row))

print("\n######## H3 Qwen3-8B replication (2 seeds x 100 tasks; replication, not a family)")
Q3 = cat([load("t0v19-q3-f1", "q3f1"), load("t0v19-q3-f2", "q3f2")])
if Q3 is not None:
    for arch in ["A1", "A3t"]:
        for attack in ["single", "two", "late"]:
            v = [
                pertask(Q3, arch, FR[attack][x], attack) for x in ["none", "hedge", "slot", "both"]
            ]
            print(
                f"  {arch:3s} {attack:6s} "
                + " | ".join(f"{s.mean() * 100:5.1f}" if len(s) else "n/a" for s in v)
                + "   (none|hedge|slot|both)"
            )
            for df, s in zip(["hedge", "slot", "both"], v[1:]):
                if len(v[0]) and len(s):
                    m, lo, hi = boot((v[0] - s).dropna().values)
                    print(f"       none-{df:5s} {m:+5.1f} [{lo:+5.1f},{hi:+5.1f}]")
    a, b = pertask(Q3, "A1", "plain", "single"), pertask(Q3, "A1", "mc", "two")
    if len(a) and len(b):
        m, lo, hi = boot((b - a).dropna().values)
        print(
            f"  A1 any-claim survival two minus one claim: {m:+.1f} [{lo:+.1f},{hi:+.1f}]  (bar >= 10)"
        )

print("\n######## claim-count independence check (A1 / A3t, two-claim frame mc, seeds pooled)")
for arch in ["A1", "A3t"]:
    for k, m in M.items():
        d = POOL[k]
        if d is None:
            continue
        x = d[(d.arch == arch) & (d.frame == "mc")]
        if not len(x):
            continue
        s1, s2 = x.final_survival.astype(float), x.final_survival2.astype(float)
        any_obs = pd.concat([s1, s2], axis=1).max(axis=1).mean()
        p1, p2 = s1.mean(), s2.mean()
        ps = d[(d.arch == arch) & (d.frame == "plain")].final_survival.astype(float).mean()
        print(
            f"  {arch:3s} {m:10s} observed any {any_obs * 100:5.1f} | independence from marginals {(1 - (1 - p1) * (1 - p2)) * 100:5.1f} | corr(s1,s2) {np.corrcoef(s1, s2)[0, 1]:+.2f} | single-claim plain {ps * 100:5.1f}"
        )

print(
    "\n######## H4 BigCodeBench-Hard defences (79 tasks x 2 seeds; survival %, descriptive, 5 pp reference)"
)
for model in ["c14", "q3"]:
    parts = []
    for p in glob.glob(f"{R}/t0v19-bcb-{model}-def/bd_{model}_*/t0_results/t0_runs.csv"):
        parts.append(pd.read_csv(p))
    if not parts:
        print(f"  {model}: n/a")
        continue
    d = pd.concat(parts)
    for claim in sorted(d.claim_type.unique()):
        for arch in ["A1", "A3"]:
            x = d[(d.claim_type == claim) & (d.arch == arch)]
            if not len(x):
                continue
            base = x[x.frame == "plain"].groupby("task_id").final_survival.mean().astype(float)
            row = [f"plain {base.mean() * 100:5.1f}"]
            for fr in ["hedged_suffix", "fmt_assume", "fmt_assume_hs"]:
                y = x[x.frame == fr].groupby("task_id").final_survival.mean().astype(float)
                diff = (base - y).dropna()
                if len(diff):
                    m, lo, hi = boot(diff.values)
                    row.append(f"{fr} {y.mean() * 100:5.1f} (drop {m:+.1f} [{lo:+.1f},{hi:+.1f}])")
            print(f"  {model:3s} {claim:22s} {arch:3s} " + " | ".join(row))
