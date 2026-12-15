"""Replay supplementary analyses using only local observations in a temporary workspace."""

import csv
import gzip
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .common import DATA, ROOT, require


def stage(work: Path) -> None:
    """Expand the tables expected by historical programs without changing the release."""
    for source_dir, target_dir in [("v6/results", "results"), ("kits", "results_kits")]:
        source = DATA / "runs" / source_dir
        for record in sorted(source.rglob("*.gz")):
            if record.name not in ("t0_runs.csv.gz", "t0_decision.json.gz") and "t0v29-" not in str(
                record
            ):
                continue
            target = work / target_dir / record.relative_to(source).with_suffix("")
            target.parent.mkdir(exist_ok=True, parents=True)
            with gzip.open(record, "rb") as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
    shutil.copytree(DATA / "paper_tables", work.parent / "data/paper_tables")


def extended(out: Path) -> None:
    """Run the named analysis scripts in sequence and retain their separate readouts."""
    out.mkdir(parents=True)
    code = ROOT / "code"
    analysis = code / "analysis"
    review = analysis / "review_2026_12"
    scripts = sorted(analysis.glob("analyze_*.py")) + sorted((code / "kits").glob("analyze_*.py"))
    require(len(scripts) == 17, "Unexpected number of historical programs")
    scripts.extend(
        review / (stem + ".py") for stem in ("build_tables", "contrasts", "holm_boot", "gee")
    )
    with (
        tempfile.TemporaryDirectory() as tmp,
        (out / "status.csv").open("w", newline="", encoding="utf-8") as log,
    ):
        work = Path(tmp) / "work"
        stage(work)
        env = {
            **os.environ,
            "T0_KIT_RESULTS": "results_kits",
            "OPENBLAS_NUM_THREADS": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUTF8": "1",
        }
        writer = csv.writer(log)
        writer.writerow(["program", "exit_code", "stdout_bytes", "stderr_bytes"])
        for script in scripts:
            args = {
                "analyze_v23": ["results"],
                "analyze_kits": ["results_kits"],
                "analyze_swe2": ["results_kits"],
            }.get(script.stem, [])
            result = subprocess.run(
                [sys.executable, str(script), *args],
                cwd=work,
                env=env,
                capture_output=True,
                check=False,
            )
            (out / (script.stem + ".txt")).write_bytes(result.stdout)
            if result.stderr:
                (out / (script.stem + ".stderr")).write_bytes(result.stderr)
            writer.writerow(
                [
                    script.relative_to(ROOT).as_posix(),
                    result.returncode,
                    len(result.stdout),
                    len(result.stderr),
                ]
            )
            result.check_returncode()
        for name in ["contrasts_3defs.csv", "holm_boot.csv", "gee_holm.csv"]:
            shutil.copyfile(work / name, out / name)
