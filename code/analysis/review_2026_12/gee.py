"""Estimate marginal associations in a supplementary model with repeated observations.

Fit an exchangeable GEE by model–task cluster. Retain the reason a fit failed,
and withhold odds ratios when uncertainty could not be estimated. This diagnostic
does not contribute to the primary paired contrasts.
"""

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests


def contrasts(frame, outcome, claim):
    """Use the tool supervisor as the reference within one claim class."""
    subset = frame.loc[frame.claim_type == claim].copy()
    subset["y"] = subset[outcome]
    subset["arch"] = pd.Categorical(subset.arch, categories=["A3", "A1", "A2", "A4"])
    subset = subset.sort_values("cluster")
    fit = None
    status = "estimated"
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        try:
            fit = smf.gee(
                "y ~ C(arch) + C(mdl)",
                groups="cluster",
                data=subset,
                family=sm.families.Binomial(),
                cov_struct=sm.cov_struct.Exchangeable(),
            ).fit()
        except (ValueError, FloatingPointError, np.linalg.LinAlgError, OverflowError) as error:
            status = type(error).__name__
        if fit is not None and not fit.converged:
            status = "nonconverged"
        for arm in ["A1", "A2", "A4"]:
            values = np.full(4, np.nan)
            reason = status
            if status == "estimated":
                key = f"C(arch)[T.{arm}]"
                bounds = fit.conf_int().loc[key].to_numpy()
                values = np.r_[np.exp(np.r_[fit.params[key], bounds]), fit.pvalues[key]]
                if not np.isfinite(values).all():
                    reason = "undefined uncertainty"
                    values[:] = np.nan
            yield dict(
                defn=outcome,
                claim=claim,
                contrast=f"{arm} vs A3",
                OR=values[0],
                lo=values[1],
                hi=values[2],
                p=values[3],
                status=reason,
                warnings=" | ".join(sorted({w.category.__name__ for w in recorded})),
            )


def main():
    """Adjust available tests within each survival definition and report missing fits."""
    frame = pd.read_csv("r16.csv.gz", low_memory=False)
    frame["cluster"] = frame.mdl + "|" + frame.task_id
    rows = [
        row
        for outcome in ["s_report", "s_refined"]
        for claim in sorted(frame.claim_type.unique())
        for row in contrasts(frame, outcome, claim)
    ]
    table = pd.DataFrame(rows)
    for definition in table.defn.unique():
        mask = (table.defn == definition) & table.p.notna()
        if mask.any():
            table.loc[mask, "p_holm"] = multipletests(table.loc[mask, "p"], method="holm")[1]
    table.to_csv("gee_holm.csv", index=False)
    print(table.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
