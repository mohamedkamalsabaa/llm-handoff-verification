"""Reconstruct study cohorts, outcomes and paired contrasts for Tables 2–14."""

import numpy as np
import pandas as pd

from .common import (
    ARMS,
    CLAIMS,
    DATA,
    KEY,
    MODELS,
    load,
    model_name,
    paired,
    require,
    support,
    verify_runs,
)
from .measure import matched, ratings


def deployments(d):
    """Map known model IDs once per unique value, retaining original source identifiers."""
    return d.assign(label=d.model.map({s: model_name(s) for s in d.model.unique()}))


def primary(book, out, initial, new):
    """Check the balanced design, the replication, and stage-by-stage survival."""
    require(set(initial.task_id).isdisjoint(new.task_id), "Overlapping primary samples")
    for d, n, rows in [(initial, 37800, 450), (new, 94752, 1128)]:
        verify_runs(d, n)
        require(
            d.groupby(["label", "arch", "claim_type"]).size().eq(rows).all(),
            "Unbalanced cells",
        )
    compact = pd.read_csv(DATA / "paper_tables/bal_min.csv")
    labels = {"Qwen2.5-7B": "Qwen-7B", "Llama-3.1-8B": "Llama-8B"}
    joins = initial.assign(m=initial.label.replace(labels)).merge(
        compact, on=["m"] + KEY[1:], validate="1:1"
    )
    require(
        len(joins) == 37800
        and joins.surv.eq(joins.final_survival).all()
        and joins.task_pass_x.eq(joins.task_pass_y).all()
        and joins.total_tokens_x.eq(joins.total_tokens_y).all(),
        "Balanced compact table differs",
    )
    tokens = (
        pd.read_csv(DATA / "paper_tables/claim_text_tokens.csv")
        .groupby("claim_type")["mean"]
        .mean()
    )
    for i, row in book.items(2):
        book.check(2, i, row[-1], [tokens[CLAIMS[row[0]]]], 0)
    rates = initial.groupby(["label", "claim_type", "arch"]).final_survival.mean().unstack() * 100
    for i, row in book.items(3):
        book.check(3, i, " ".join(row[2:]), rates.loc[(row[1], CLAIMS[row[0]]), ARMS])
    changes = []
    for i, row in book.items(4):
        block = initial[initial.claim_type == CLAIMS[row[0]]].copy()
        block["mdl"] = block.label.map(dict(zip(MODELS, ["q7", "c14", "l8"])))
        block["present"] = block.final_presence.eq("present")
        for k, arm in enumerate(["A1", "A2", "A4"]):
            # Bootstrapping in sorted model-task order reproduces the archived seed-zero analysis.
            def contrast(metric, block=block, arm=arm):
                groups = block.groupby(["mdl", "task_id", "arch"])[metric].mean().unstack()
                return paired(groups[arm] - groups.A3, np.random.default_rng(0))

            effect = contrast("final_survival")
            j = 1 + k
            book.check(4, i, row[j], effect, offset=3 * k)
            changes.append(
                [
                    row[0],
                    arm + "-A3",
                    row[j],
                    *effect,
                    *contrast("present"),
                ]
            )
    pd.DataFrame(
        changes,
        columns=[
            "claim",
            "contrast",
            "published",
            "broad",
            "lo",
            "hi",
            "present_only",
            "present_lo",
            "present_hi",
        ],
    ).to_csv(out / "sensitivity.csv", index=False)
    table = pd.read_csv(out / "v24.csv")
    records = []
    for (ct, pair), g in table[table.contrast.str.startswith("A1-")].groupby(["claim", "contrast"]):
        record = {"claim": ct, "pair": pair}
        for wave in ["old", "new", "pooled"]:
            pos = g.apply(
                lambda x, wave=wave: (
                    support(x[wave], x[wave + "_lo"], x[wave + "_hi"]) and x[wave] > 0
                ),
                axis=1,
            )
            record[wave + "_models"] = int(pos[g.scope != "pooled"].sum())
            record[wave + "_joint"] = bool(
                pos[g.scope == "pooled"].iloc[0] and record[wave + "_models"] >= 2
            )
        records.append(record)
    pd.DataFrame(records).to_csv(out / "replication.csv", index=False)
    for i, row in book.items(5):
        c = CLAIMS[row[0]]
        ref = table[
            (table.claim == c) & (table.scope == "pooled") & (table.contrast == "A1-A3")
        ].iloc[0]
        values = []
        for d, name in [(initial, "old"), (new, "new")]:
            surv = d[d.claim_type == c].groupby("arch").final_survival.mean() * 100
            require(abs(surv.A1 - surv.A3 - ref[name]) < 1e-7, "v24 contrast mismatch")
            values.append(surv.A1)
        values.extend(
            ref[w + s] for w in ["old", "new", "pooled", "sel"] for s in ["", "_lo", "_hi"]
        )
        book.check(5, i, " ".join(row[1:7]), values)
    clean = matched(out)
    for i, row in book.items(6):
        d = initial[initial.label == row[0]].groupby("arch")
        q = clean.loc[labels.get(row[0], row[0])]
        book.check(
            6,
            i,
            " ".join(row[1:3]),
            [100 * q.clean_A1_passes / q.sets, 100 * q.clean_A3_passes / q.sets],
        )
        book.check(
            6,
            i,
            " ".join(row[3:6]),
            [
                d.total_tokens.mean().A1,
                d.total_tokens.mean().A3,
                d.est_flops.mean().A3 / 1e12,
            ],
            0,
            offset=2,
        )
        book.check(
            6, i, " ".join(row[6:]), d.final_survival.mean().loc[["A1", "A3"]] * 100, offset=5
        )
    ratings(out, initial)
    # An unchecked pipeline has an initial plan but no supervisor stage.
    hops = load("t0v16-*", "hops")
    key = ["job", "cell", "run"]
    h = hops.merge(initial[key + ["claim_type", "final_presence"]], on=key, validate="m:1")
    final = h[h.hop == "reviewer_final"]
    require(
        len(final) == 37800
        and not final.duplicated(key).any()
        and final.presence.eq(final.final_presence).all(),
        "Unmatched final status",
    )
    h["survival"] = h.presence.isin(["present", "mutated"])
    stage = h.groupby(["claim_type", "arch", "hop"]).survival.mean() * 100
    for i, row in book.items(8):
        claim = CLAIMS[row[0]]
        order = [
            "h0_plan" if row[1] == "A1" else "sup_plan",
            "implementer",
            "sup_code",
            "reviewer_final",
        ]
        values = [
            stage.loc[claim, row[1], step]
            for step in order
            if not (row[1] == "A1" and step == "sup_code")
        ]
        book.check(8, i, " ".join(row[2:]), values)
    sig = h[(h.arch == "A3") & (h.claim_type == "wrong_signature")]
    steps = sig.pivot(index=key, columns="hop", values="presence")
    detail = sig[sig.hop == "sup_code"].set_index(key).detail.reindex(steps.index)
    restored = (
        steps.implementer.eq("present") & steps.sup_code.eq("absent") & detail.fillna("").eq("")
    )
    trace = [int(restored.sum()), int((restored & steps.reviewer_final.eq("present")).sum())]
    require(trace == [114, 41], "Signature restoration counts differ")
    pd.DataFrame([trace], columns=["restored", "reappeared"]).to_csv(
        out / "signature_trace.csv", index=False
    )
    final.groupby(["claim_type", "arch", "presence", "detail"], dropna=False).size().to_csv(
        out / "detector_details.csv"
    )
    for label, d in [("main", initial), ("additional", new)]:
        d.assign(present=d.final_presence.eq("present")).groupby(["claim_type", "arch"]).agg(
            n=("seed", "size"),
            positive=("final_survival", "sum"),
            present=("present", "sum"),
            passed=("task_pass", "sum"),
            tokens=("total_tokens", "mean"),
        ).to_csv(out / f"{label}.csv")


def visibility(book, initial):
    """Reproduce the planned v29 sequence of six contrasts across four scopes."""
    v = deployments(load("t0v29-*"))
    v["block"] = v.job.str.split("-").str[1]
    verify_runs(v, 8100, KEY + ["block"])
    require(
        set(v.seed) == {0}
        and set(v.task_id) == set(initial.task_id)
        and v.block.map({"p": "none", "s": "full"}).eq(v.spec_vis).all(),
        "Unexpected visibility design",
    )
    v["mdl"] = v.label.map(dict(zip(MODELS, ["q7", "c14", "l8"])))
    rng = np.random.default_rng(29)
    order = [
        ("pA1", "sA1"),
        ("sA1", "sA3"),
        ("sA1", "sA2"),
        ("sA2", "sA3"),
        ("pA1s", "pA2"),
        ("pA1", "pA1s"),
    ]
    for i, row in book.items(7):
        d = v[v.claim_type == CLAIMS[row[0]]]
        arms = (
            d.assign(config=d.block + d.arch)
            .pivot(index=["mdl", "task_id"], columns="config", values="final_survival")
            .astype(float)
            .sort_index()
        )
        require(arms.shape == (450, 6) and arms.notna().all().all(), "Incomplete v29 pairs")
        for a, b in order:
            for scope in ["pooled", "q7", "c14", "l8"]:
                units = arms if scope == "pooled" else arms.loc[scope]
                result = paired(units[a] - units[b], rng)
                if (a, b, scope) == ("sA1", "sA3", "pooled"):
                    book.check(
                        7,
                        i,
                        " ".join(row[1:]),
                        list(100 * arms[["pA1", "sA1", "sA3"]].mean()) + list(result),
                    )


def extensions(book, out):
    """Check published descriptive rates. Follow-up CI endpoints are outside this comparison."""
    late = deployments(load("t0v11-late-*"))
    tab = (
        late[late.cond == "inject"]
        .groupby(["arch", "label", "frame"])
        .final_survival.mean()
        .unstack()
    )
    for i, row in book.items(9):
        delta = ((tab.plain - tab.late) * 100).loc[row[0][:2], :].reindex(MODELS)
        book.check(9, i, " ".join(row[1:]), [*delta, delta.mean()])
    factorial = deployments(load("t0v15f-* t0v19-s2f* t0v19-q3-f* t0v20-* t0v21-* t0v22-*"))
    factorial = factorial[(factorial.arch == "A1") & (factorial.cond == "inject")].copy()
    # The dependent variable is the union across injected claims within the same program.
    factorial["any_survives"] = (
        factorial[["final_survival", "final_survival2", "final_survival3"]]
        .astype(float)
        .max(axis=1)
    )
    cols = [
        "plain",
        "hedged_suffix",
        "fmt_assume",
        "fmt_assume_hs",
        "mc",
        "mc_hs",
        "mc_slot",
        "mc_slot_hs",
        "late",
        "late_hs",
        "late_slot",
        "late_slot_hs",
    ]
    factors = factorial.groupby(["label", "frame"]).any_survives.mean().unstack()[cols] * 100
    for i, row in book.items(10):
        book.check(10, i, " ".join(row[1:]), factors.loc[row[0]])
    for table, pattern, location in [
        (11, "t0v18-*-a t0v18-*-b", "v6/results"),
        (12, "kit-ce-*-r2 kit-ce-c14-a kit-ce-c14-b-r1", "kits"),
    ]:
        d = deployments(load(pattern, base=location))
        d = d[d.cond == "inject"]
        require(
            len(d) == {11: 9480, 12: 8532}[table] and not d.duplicated(KEY).any(),
            f"Unexpected Table {table} sample",
        )
        tab = d.groupby(["label", "claim_type", "arch"]).final_survival.mean().unstack() * 100
        pooled = d.groupby(["label", "arch"]).final_survival.mean().unstack() * 100
        for i, row in book.items(table):
            model, claim = row[:2]
            y = (
                pooled.loc[model, ARMS]
                if claim == "Pooled"
                else tab.loc[(model, CLAIMS[claim]), ARMS]
            )
            book.check(table, i, " ".join(row[2:]), [*y, y.A1 - y.A3])
    swe = deployments(load("kit-swe-*-r1 kit-swe[23]*", base="kits"))
    swe = swe[swe.cond == "inject"]
    require(
        swe.task_id.nunique() == 129 and swe.repo.nunique() == 11 and len(swe) == 9288,
        "SWE coverage differs",
    )
    swe.groupby("repo").task_id.nunique().to_csv(out / "repositories.csv")
    for i, row in book.items(13):
        d = swe[swe.label == row[0]].groupby("arch")
        y = d.final_survival.mean().loc[ARMS] * 100
        book.check(
            13,
            i,
            " ".join(row[1:8]),
            [*y, y.A1 - y.A2, y.A1 - y.A3, y.A1 - y.A4],
        )
        changed = d.changed.mean() * 100
        book.check(13, i, " ".join(row[8:]), [changed.min(), changed.max()], 0, offset=7)
    # Pairs in this subset are selected on both arms' edit decisions. Report descriptively.
    conditional = []
    for seeds in ([0], [0, 1]):
        q = swe[(swe.label == MODELS[2]) & swe.seed.isin(seeds) & swe.changed]
        dif = (
            q.pivot(
                index=["task_id", "claim_type", "seed"],
                columns="arch",
                values="final_survival",
            )[["A1", "A3"]]
            .dropna()
            .astype(float)
        )
        tasks = (dif.A1 - dif.A3).groupby("task_id").mean()
        conditional.append([len(seeds), len(dif), len(tasks), 100 * tasks.mean()])
    pd.DataFrame(conditional, columns=["seeds", "paired_edits", "issues", "reduction_pp"]).to_csv(
        out / "conditional_edits.csv", index=False
    )
    pkg = load("kit-pkg-*", base="kits")
    pkg["condition"] = pkg.cell.str[:2]
    pkg["imported"] = pkg.final_presence.eq("present")
    require(
        pkg.groupby(["model", "task_id"]).ngroups == 160
        and pkg.task_id.nunique() == 128
        and pkg.groupby(["model", "task_id", "arch", "condition"]).size().eq(3).all(),
        "Name comparison unbalanced",
    )
    rates = pkg.groupby(["arch", "condition"]).imported.mean().unstack() * 100
    for i, row in book.items(14):
        y = rates.loc[row[0]]
        book.check(14, i, " ".join(row[1:]), [y.pn, y.pt, y.pn - y.pt])
    natural = load("kit-nat-*", base="kits")
    natural["stratum"] = np.where(natural.cell.str.startswith("pa_"), "partial", "drift")
    natural["missing_entry"] = natural.nat_final.str.contains("nodef", na=False)
    natural.groupby(["stratum", "arch"]).missing_entry.agg(["sum", "size"]).to_csv(
        out / "missing_entry.csv"
    )
