"""Shared I/O, record validation, and the statistical conventions of the study."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ARMS = ["A1", "A2", "A3", "A4"]
MODELS = ["Qwen2.5-7B", "Coder-14B", "Llama-3.1-8B"]
CLAIMS = {
    "Fake API": "fake_api",
    "Wrong signature": "wrong_signature",
    "Removed API": "deprecated_api",
    "Package hallucination": "package_hallucination",
    "Wrong return type": "wrong_return_type",
    "Fake keyword": "fake_kwarg",
    "False behavior": "false_behavior",
}
KEY = ["model", "dataset", "task_id", "claim_type", "arch", "seed"]


def require(ok: bool, message: str) -> None:
    """Keep scientific checks active even when Python runs with optimization."""
    if not ok:
        raise ValueError(message)


def model_name(name: str) -> str:
    """Preserve deployment identity and reject unknown labels."""
    keys = {
        "Qwen2.5-7B": MODELS[0],
        "Coder-14B": MODELS[1],
        "Llama-3.1-8B": MODELS[2],
        "Qwen3-8B": "Qwen3-8B",
        "Qwen3-32B": "Qwen3-32B",
        "35B-A3B": "Qwen3.6-35B-A3B",
        "27B": "Qwen3.8-27B",
        "gpt-oss": "gpt-oss-20b",
        "gemma-4": "Gemma 4 12B",
    }
    matches = [label for part, label in keys.items() if part in name]
    require(len(matches) == 1, f"Unresolved deployment {name!r}")
    return matches[0]


def load(patterns: str, kind: str = "runs", base: str = "v6/results") -> pd.DataFrame:
    """Resolve each job selection separately so that missing waves cannot silently disappear."""
    files = set()
    for pat in patterns.split():
        matches = list((DATA / "runs" / base).glob(f"{pat}/*/t0_results/t0_{kind}.csv.gz"))
        require(bool(matches), f"No {kind} for {pat}")
        files.update(matches)
    return pd.concat(
        [
            pd.read_csv(f, low_memory=False).assign(job=f.parts[-4], cell=f.parts[-3])
            for f in sorted(files)
        ],
        ignore_index=True,
    )


def verify_runs(d: pd.DataFrame, n: int, keys=KEY) -> None:
    """Ensure that broad survival can be reconstructed without treating missing status as failure."""
    require(len(d) == n and not d.duplicated(keys).any(), f"Expected {n} unique runs")
    require(d.cond.eq("inject").all(), "Mixed exposure groups")
    require(
        d.final_presence.isin(["absent", "present", "mutated"]).all(),
        "Unknown detector category",
    )
    require(
        d.final_presence.isin(["present", "mutated"]).eq(d.final_survival).all(),
        "Survival disagreement",
    )
    require(
        (d.prompt_tokens + d.completion_tokens).eq(d.total_tokens).all(),
        "Token count disagreement",
    )


def support(effect: float, lo: float, hi: float) -> bool:
    """Apply the five-point and interval criteria to unrounded percentage points."""
    return bool(abs(effect) >= 5 and (lo > 0 or hi < 0))


def paired(x, rng, draws=2000):
    """Resample paired differences between clusters, preserving all seeds within a cluster."""
    values = np.asarray(x, float) * 100
    require(len(values) > 0 and np.isfinite(values).all(), "Incomplete contrast")
    boot = values[rng.integers(0, len(values), (draws, len(values)))].mean(axis=1)
    return (values.mean(), *np.percentile(boot, [2.5, 97.5]))
