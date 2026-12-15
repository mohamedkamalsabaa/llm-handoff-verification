"""Orchestrate a deterministic audit without imports from the inference harness."""

import argparse
from pathlib import Path

from .common import ROOT, load, require
from .extended import extended
from .intervals import compare
from .paper import Ledger
from .replay import offline_build, replay
from .robustness import diagnostics, figures, post_review
from .tables import deployments, extensions, primary, visibility


def main():
    """Use a new directory to prevent stale outputs from masquerading as a complete replay."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "audit_output")
    parser.add_argument(
        "--extended",
        action="store_true",
        help="Replay supplementary historical scripts and review models",
    )
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    require(not any(output.iterdir()), "Select a new or empty directory with --out")
    offline_build(output)
    replay(output)
    book = Ledger()
    initial = deployments(load("t0v16-*"))
    new = deployments(load("t0v24a-*"))
    primary(book, output, initial, new)
    visibility(book, initial)
    extensions(book, output)
    diagnostics(output, initial, new)
    figures(output, initial)
    post_review(output)
    book.save(output)
    compare(output)
    if args.extended:
        extended(output / "extended")
    print("Audit completed. See ledger.csv for per-field comparisons.")


if __name__ == "__main__":
    main()
