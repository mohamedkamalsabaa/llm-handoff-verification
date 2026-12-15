"""Sensitivity checks that preserve the original scoring rule and study population."""

import numpy as np
import pandas as pd

from .common import load, paired, require


def diagnostics(out, initial, new):
    """Distinguish observed negative decisions from identifiable probe failures."""
    hops = load("t0v16-*", "hops")
    keys = ["job", "cell", "run"]
    final = hops.loc[hops.hop == "reviewer_final", keys + ["detail"]]
    scored = initial.merge(final, on=keys, validate="1:1")
    # These codes identify a restricted failure set. Missing explanations do not prove success.
    flags = ["syntax_error", "no_entry_def", "call_error", "call_unparsable", "empty"]
    scored["flag"] = scored.detail.isin(flags)
    require(
        scored.loc[scored.flag, "final_presence"].eq("absent").all(),
        "Unexpected status for failure",
    )
    scored["assessable"] = scored.final_survival.where(~scored.flag)
    scored.groupby(["claim_type", "arch"]).agg(
        n=("seed", "size"),
        flagged=("flag", "sum"),
        original=("final_survival", "mean"),
        restricted=("assessable", "mean"),
    ).to_csv(out / "failure_sensitivity.csv")
    # Collect prior exposure from recorded injections instead of treating novelty as a date claim.
    prior = load("t0v6-* t0v7-* t0v8-* t0v9-* t0v1[0-5]* t0v1[7-9]* t0v2[0-3]*")
    ids = set(prior.loc[prior.cond == "inject", "task_id"])
    ids.update(load("t0v5-[qc]*-??", base="results/v5").query('cond=="inject"').task_id)
    seen = new.task_id.isin(ids)
    new.loc[seen, ["dataset", "task_id"]].drop_duplicates().sort_values(
        ["dataset", "task_id"]
    ).to_csv(out / "earlier_tasks.csv", index=False)
    # Jointly sample a task across models as an alternative to treating model-task pairs as units.
    results = []
    for name, d in [
        ("main", initial),
        ("additional", new),
        ("outside_earlier", new[~seen]),
    ]:
        for claim, g in d.groupby("claim_type"):
            scores = g.groupby(["task_id", "arch"]).final_survival.mean().unstack()
            results.append(
                [
                    name,
                    claim,
                    len(scores),
                    *paired(scores.A1 - scores.A3, np.random.default_rng(2026)),
                ]
            )
    pd.DataFrame(results, columns=["sample", "claim", "n", "delta", "lo", "hi"]).to_csv(
        out / "shared_task.csv", index=False
    )
    tables = []
    for label, pattern, base in [
        ("v16", "t0v16-*", "v6/results"),
        ("v24A", "t0v24a-*", "v6/results"),
        ("v29", "t0v29-*", "v6/results"),
        ("BCB", "t0v18-*-a t0v18-*-b", "v6/results"),
        ("ClassEval", "kit-ce-*-r2 kit-ce-c14-a kit-ce-c14-b-r1", "kits"),
        ("SWE", "kit-swe-*-r1 kit-swe[23]*", "kits"),
        ("Packages", "kit-pkg-*", "kits"),
    ]:
        frame = load(pattern, base=base)
        tables.append(
            [
                label,
                pattern,
                frame.task_id.nunique(),
                len(frame),
                frame.cond.eq("inject").sum(),
                frame.cond.eq("clean").sum(),
            ]
        )
    pd.DataFrame(
        tables, columns=["study", "selector", "tasks", "total", "injected", "clean"]
    ).to_csv(out / "study_inventory.csv", index=False)
    control = load("t0v26-*")
    both = control.merge(
        initial, on=["model", "claim_type", "seed", "arch", "task_id"], validate="1:1"
    )
    require(len(both) == len(control) == 5760, "Incomplete environment matches")
    change = 100 * (both.final_survival_x.astype(float) - both.final_survival_y.astype(float))
    change.groupby(both.arch).agg(["size", "mean"]).rename(columns={"mean": "change_pp"}).to_csv(
        out / "environment.csv"
    )


def figures(out, initial):
    """Verify figure inputs separately from the tables and export data-derived coordinates."""
    from .common import MODELS, model_name
    from .paper import exhibits

    df = load("t0v14s-a-*")
    df = df[(df.cond == "inject") & (df.arch == "A1") & df.cell.str.startswith("cn_")].copy()
    df["survives"] = (
        df[["final_survival", "final_survival2", "final_survival3"]].astype(float).max(axis=1)
    )
    df["Model"] = df.model.map(model_name).map(
        dict(zip(MODELS, ["Qwen 7B", "Coder 14B", "Llama 8B"]))
    )
    df["Condition"] = df.frame.map(
        {"plain": "One claim", "mc": "Two claims", "mc3": "Three claims", "mc_slot": "Two + slot"}
    )
    rates = df.groupby(["Condition", "Model"])[["survives", "task_pass"]].mean() * 100
    source = pd.DataFrame(
        exhibits()["figure2"], columns=["Condition", "Model", "survives", "task_pass"]
    ).set_index(["Condition", "Model"])
    require(
        len(rates) == len(source) == 12 and np.allclose(rates.loc[source.index], source),
        "Figure 2 inputs disagree",
    )
    rates.to_csv(out / "figure2.csv")
    subset = initial[
        initial.claim_type.isin(["wrong_signature", "package_hallucination", "wrong_return_type"])
    ]
    stats = subset.groupby(["label", "arch"]).agg(
        tokens=("total_tokens", "mean"), survival=("final_survival", "mean"), n=("seed", "size")
    )
    rows = []
    for model, arm, tok, rate in exhibits()["figure3"]:
        sample = stats.loc[model, arm]
        require(sample.n == 1350, "Unexpected Figure 3 sample")
        require(
            tok == round(sample.tokens) and rate == round(sample.survival * 100, 1),
            f"Figure 3 mismatch for {model} {arm}",
        )
        rows.append([model, arm, tok, rate, sample.tokens, sample.survival * 100])
    require(len(rows) == 12, "Incomplete Figure 3")
    pd.DataFrame(
        rows, columns=["model", "arm", "pdf_tokens", "pdf_rate", "mean_tokens", "mean_rate"]
    ).to_csv(out / "figure3.csv", index=False)


def post_review(out):
    """Keep the initial, additional and combined reviewer samples distinguishable."""
    frames = []
    for pattern in ["t0v23-*", "t0v24f-*"]:
        d = load(pattern)
        frames.append(
            d[(d.claim_type == "wrong_signature") & (d.arch == "A3") & (d.cond == "inject")]
        )
    rows = []
    for label, d in zip(["initial", "additional", "combined"], [*frames, pd.concat(frames)]):
        paired_rates = d.groupby(["model", "task_id"])[
            ["final_survival", "final_survival_post"]
        ].mean()
        change = paired_rates.final_survival - paired_rates.final_survival_post
        # This sensitivity check uses its own random stream. Historical intervals are in the replay.
        rows.append(
            [
                label,
                len(change),
                *list(paired_rates.mean() * 100),
                *paired(change, np.random.default_rng(2026)),
            ]
        )
    pd.DataFrame(rows, columns=["sample", "pairs", "pre", "post", "delta", "lo", "hi"]).to_csv(
        out / "post_review.csv", index=False
    )
