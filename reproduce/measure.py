"""Audit the matched pass analysis and the validation sample independently of report tables."""

import numpy as np
import pandas as pd

from .common import DATA, load, model_name, require


def ratio(loss: float, gain: float) -> float:
    """Report a positive crossover only when the observed effects have opposite directions."""
    return 100 * loss / (loss + gain) if loss > 0 and gain > 0 else float("nan")


def pass_summary(pairs: pd.DataFrame, task_weighted=False):
    """Resample tasks jointly across arms and conditions to preserve the pairing."""
    require(not pairs.isna().any().any(), "Incomplete matched set")
    d = pairs.astype(int)
    counts = d.groupby(level=["dataset", "task_id"]).sum()
    size = d.groupby(level=["dataset", "task_id"]).size().to_numpy()
    clean = (counts["clean", "A3"] - counts["clean", "A1"]).to_numpy()
    gain = (counts["inject", "A3"] - counts["inject", "A1"]).to_numpy()
    # A task can contribute different numbers of claims and seeds across waves.
    # Weighting by those counts targets the empirical run distribution of Table 6.
    weights = np.ones_like(size) if task_weighted else size
    values = np.column_stack([clean / size, gain / size]) * weights[:, None]
    index = np.random.default_rng(2026).integers(0, len(size), (2000, len(size)))
    draws = 100 * values[index].sum(axis=1) / weights[index].sum(axis=1)[:, None]
    delta, g = 100 * values.sum(axis=0) / weights.sum()
    low, high = np.percentile(draws, [2.5, 97.5], axis=0)
    return dict(
        tasks=len(size),
        sets=len(d),
        clean_delta=delta,
        clean_low=low[0],
        clean_high=high[0],
        gain=g,
        gain_low=low[1],
        gain_high=high[1],
        threshold=ratio(-delta, g),
        **{
            f"{c}_{a}_passes": int(d[c, a].sum()) for c in ["clean", "inject"] for a in ("A1", "A3")
        },
    )


def matched(out):
    """Validate which rows survive cross-wave selection before estimating clean cost."""
    waves = [
        ("v5", "t0v5-[qc]*-??"),
        ("v6llama", "t0v6-llama-*"),
        ("v6claims", "t0v6-claims-*"),
        ("v8c1", "t0v8-c1-*"),
        ("v8c2", "t0v8-c2-*"),
    ]
    sources = []
    for source, pattern in waves:
        d = load(pattern, base="results/v5" if source == "v5" else "v6/results")
        if "frame" in d:
            d = d[d.frame == "plain"]
        d = d[d.arch.isin(["A1", "A3"])].copy()
        d["m"] = d.model.map(model_name).replace(
            {"Qwen2.5-7B": "Qwen-7B", "Llama-3.1-8B": "Llama-8B"}
        )
        sources.append(d.assign(src=source))
    raw = pd.concat(sources, ignore_index=True)
    unit = ["m", "dataset", "task_id", "claim_type", "seed"]
    key = unit + ["cond", "arch"]
    reference = pd.read_csv(DATA / "paper_tables/canon_min.csv")
    ref = reference[reference.arch.isin(["A1", "A3"])]
    require(
        len(raw) == 39600 and raw[raw.cond == "clean"].final_survival.isna().all(),
        "Unexpected clean score coverage",
    )
    require(raw.task_pass.dtype == bool, "Invalid binary pass labels")
    first = raw.drop_duplicates(key)
    j = first.merge(ref, on=key + ["src"], how="outer", validate="1:1", indicator=True)
    require(
        len(j) == 34848
        and j._merge.eq("both").all()
        and j.task_pass_x.eq(j.task_pass_y).all()
        and j.total_tokens_x.eq(j.total_tokens_y).all(),
        "Canonical pass or token totals differ",
    )
    repeats = raw[raw.duplicated(key)].merge(first, on=key, validate="m:1")
    repeats["pass_change"] = repeats.task_pass_x.ne(repeats.task_pass_y)
    repeats["token_change"] = repeats.total_tokens_x.ne(repeats.total_tokens_y)
    repeats.groupby(["src_x", "src_y"]).agg(
        rows=("arch", "size"),
        pass_change=("pass_change", "sum"),
        token_change=("token_change", "sum"),
    ).to_csv(out / "repeated_keys.csv")
    rows = []
    for method, sample in [
        ("first", first),
        ("last", raw.drop_duplicates(key, keep="last")),
        ("all", raw),
        ("equal_tasks", first),
    ]:
        mat = sample.pivot(index=["src"] + unit, columns=["cond", "arch"], values="task_pass")
        require(mat.shape[1] == 4, "Four response columns required")
        for model, block in mat.groupby(level="m"):
            rows.append(
                dict(
                    method=method,
                    model=model,
                    **pass_summary(block, method == "equal_tasks"),
                )
            )
    summary = pd.DataFrame(rows)
    summary.to_csv(out / "matched.csv", index=False)
    return summary[summary.method == "first"].set_index("model")


def ratings(out, initial):
    """Keep observed decisions distinct from the identity and independence of annotators."""
    base = DATA / "detector_validation"
    key = pd.read_csv(base / "set_A_60_key.csv")

    def sheet(tag):
        return pd.read_excel(base / f"set_A_60_{tag}.xlsx").set_index("id").sort_index()

    blank = sheet("blank")
    runs = initial.assign(dir=initial.job + "/" + initial.cell)
    labels = (
        key.merge(runs, on=["dir", "dataset", "task_id", "arch", "seed"], validate="1:1")
        .set_index("id")
        .sort_index()
    )
    require(
        len(labels) == 60 and labels.detector_survival.eq(labels.final_survival).all(),
        "Rating keys disagree with logs",
    )
    for tag in ("rater1", "rater2"):
        d = sheet(tag)
        require(
            d.index.equals(labels.index) and d.code.fillna("").equals(blank.code.fillna("")),
            "Rating items differ",
        )
        require(
            d.index[d.false_claim != blank.false_claim].tolist() == ["V005"],
            "Unexpected rating sheet changes, reassess the claim fields",
        )
        require(
            d[["label_present", "label_partial_or_mutated"]].isin([0, 1]).all().all(),
            "Missing or invalid rating",
        )
        labels[tag] = d.label_present * 2 + d.label_partial_or_mutated
    rows = []
    for definition in ["binary", "three_category"]:
        votes = labels[["rater1", "rater2"]]
        if definition == "binary":
            votes = votes.gt(0).astype(int)
        a, b = votes.rater1, votes.rater2
        observed = a.eq(b).mean()
        chance = (a.value_counts(normalize=True) * b.value_counts(normalize=True)).sum()
        rows.append(
            [
                definition,
                len(a),
                int(a.eq(b).sum()),
                (observed - chance) / (1 - chance),
                ",".join(labels.index[a != b]),
            ]
        )
    pd.DataFrame(rows, columns=["coding", "n", "agree", "kappa", "disputed"]).to_csv(
        out / "agreement.csv", index=False
    )
    a, b = labels.rater1.gt(0), labels.rater2.gt(0)
    rows = []
    for omit in [[], ["V005"]]:
        # Exclusion is a sensitivity analysis and does not create a corrected rating.
        d = labels[a == b].drop(omit)
        tn, fp, fn, tp = (
            pd.crosstab(d.rater1.gt(0), d.detector_survival)
            .reindex(index=[False, True], columns=[0, 1], fill_value=0)
            .values.ravel()
        )
        rows.append(
            [
                ",".join(omit) or "none",
                len(d),
                tp,
                fp,
                fn,
                tn,
                tp / (tp + fp),
                tp / (tp + fn),
                tn / (tn + fp),
                (tp + tn) / len(d),
            ]
        )
    pd.DataFrame(
        rows,
        columns=[
            "additional_exclusion",
            "n",
            "tp",
            "fp",
            "fn",
            "tn",
            "precision",
            "recall",
            "specificity",
            "agreement",
        ],
    ).to_csv(out / "validation.csv", index=False)
