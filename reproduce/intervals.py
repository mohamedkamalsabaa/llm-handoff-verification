"""Audit published follow-up intervals separately from the independently computed estimates."""

import numpy as np
import pandas as pd

from .common import CLAIMS, DATA, MODELS, load, paired, require
from .paper import Ledger, exhibits, numeric


def compare(out):
    """Report discrepancies without replacing the published or archived endpoints."""
    base = DATA / "paper_tables"
    paper = exhibits()["intervals"]
    book = Ledger()
    rows = []

    def record(t, key, values, source):
        a, b = paper[str(t)][sum(r[0] == t for r in rows)]
        x, y = [float(np.round(v, 1)) for v in values]
        status = "sensitivity only" if t == 14 else ("matches" if (a, b) == (x, y) else "differs")
        rows.append([t, key, a, b, x, y, source, status])

    late = pd.read_csv(base / "later/late_v11.csv")
    for arm, _ in book.items(9):
        for m in ["Qwen-7B", "Coder-14B", "Llama-8B", "pooled"]:
            d = late[(late.a == arm + "/plain") & (late.b == arm + "/late") & (late.model == m)]
            require(len(d) == 1, "Missing timing contrast")
            record(9, arm + " / " + m, d.iloc[0][["lo", "hi"]], "later/late_v11.csv")
    bcb = pd.read_csv(base / "bcb/bcb_contrasts_main.csv").set_index(["m", "c"])
    for key, (m, c, *_) in book.items(11):
        v = bcb.loc[(m.replace("Qwen2.5", "Qwen"), CLAIMS[c]), "A1-A3"]
        record(11, key, map(float, numeric(v.replace(",", " "))[1:]), "bcb/bcb_contrasts_main.csv")
    names = dict(zip(MODELS, ["q7", "c14", "l8"]))
    for key, (m, c, *_) in book.items(12):
        path = "kits/kits_ce_" + ("" if c == "Pooled" else "by_claim_") + "contrasts.csv"
        d = pd.read_csv(base / path)
        d = d[(d.m == names[m]) & (d.contrast == "A1-A3")]
        if c != "Pooled":
            d = d[d.claim_type == CLAIMS[c]]
        require(len(d) == 1, "Missing ClassEval contrast")
        record(12, key, 100 * d.iloc[0][["lo", "hi"]].astype(float), path)
    swe = (base / "kits/swe_seeds.txt").read_text(encoding="utf-8")
    for m, _ in book.items(13):
        section = swe.split("== " + names[m] + "\n")[1].split("== ")[0]
        for arm in ["A2", "A3", "A4"]:
            line = next(s for s in section.splitlines() if "A1-" + arm + ":" in s)
            pair = line.split("all instances")[1].split("[")[1].split("]")[0]
            record(
                13,
                m + " / A1-" + arm,
                map(float, numeric(pair.replace(",", " "))),
                "kits/swe_seeds.txt",
            )
    # A pooled source interval is absent from the per-stratum package summaries.
    # This fixed alternative is for sensitivity only. Its seed is not a recovered fact.
    reproducible_alternative(out)
    alternative = pd.read_csv(out / "followup_reanalysis.csv")
    for row in alternative[alternative.table == 14].itertuples():
        record(14, row.row, [row.low, row.high], "paired model-task bootstrap, 2000 draws, seed 0")
    require(len(rows) == sum(map(len, paper.values())) == 52, "Incomplete interval coverage")
    result = pd.DataFrame(
        rows,
        columns="table row pdf_low pdf_high comparator_low comparator_high source status".split(),
    )
    require(
        result.status.value_counts().to_dict()
        == {"matches": 41, "differs": 7, "sensitivity only": 4},
        "Interval discrepancy profile changed",
    )
    result.to_csv(out / "intervals.csv", index=False)
    print(result.groupby(["table", "status"]).size().to_string())


def reproducible_alternative(out):
    """Apply a declared analysis convention to the two unresolved follow-up tables.

    Preserve seed pairing within each unit. The original interval routines are not
    identified by the archived records, so these results are reported separately.
    """
    from .common import model_name

    rows = []

    def estimate(t, key, x, n):
        require(len(x) == n and x.notna().all(), "Incomplete paired sample")
        effect, lo, hi = paired(x, np.random.default_rng(0))
        rows.append([t, key, n, effect, lo, hi])

    bcb = load("t0v18-*-a t0v18-*-b")
    bcb["label"] = bcb.model.map(model_name)
    tab = bcb.groupby(["label", "claim_type", "task_id", "arch"]).final_survival.mean().unstack()
    for key, (m, c, *_) in Ledger().items(11):
        x = tab.xs((m, CLAIMS[c]), level=("label", "claim_type"))
        estimate(11, key, x.A1 - x.A3, 79)
    d = load("kit-pkg-*", base="kits")
    d["condition"] = d.cell.str[:2]
    d["imported"] = d.final_presence.eq("present")
    tab = d.groupby(["arch", "model", "task_id", "condition"]).imported.mean().unstack()
    for arm, _ in Ledger().items(14):
        x = tab.loc[arm]
        estimate(14, arm, x.pn - x.pt, 160)
    results = pd.DataFrame(rows, columns=["table", "row", "units", "delta", "low", "high"])
    results.to_csv(out / "followup_reanalysis.csv", index=False)
