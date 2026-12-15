"""Run the four historical analysis programs in an isolated, disposable directory."""

import base64
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from .common import DATA, ROOT, require


def offline_build(out: Path) -> None:
    """Verify notebook structure and the embedded source without executing notebook cells."""
    with tempfile.TemporaryDirectory() as folder:
        env = {**os.environ, "T0_JOB_OUTPUT": folder}
        log = subprocess.check_output(
            [sys.executable, str(ROOT / "code/jobs/make_jobs16.py")], env=env, text=True
        )
        paths = sorted(Path(folder).glob("*/*.ipynb"))
        require(len(paths) == 8, "Expected eight v16 notebooks")
        with ZipFile(ROOT / "provenance/originals.zip") as archive:
            harness = archive.read("code/harness/exp_t0v16.py")
        require(
            hashlib.md5(harness, usedforsecurity=False).hexdigest()
            == "546f24d4b872a4e74b2ef2b5c8c5505c",
            "Historical harness changed",
        )
        for path in paths:
            cells = json.loads(path.read_text())["cells"]
            require(len({c["id"] for c in cells}) == len(cells), "Nonunique cell IDs")
            source = "\n".join(c["source"] for c in cells if c["cell_type"] == "code")
            require(
                base64.b64decode(re.search(r'SRC = "([^"]+)"', source)[1]) == harness,
                "Wrong embedded source",
            )
            compile(source, str(path), "exec")
        (out / "notebooks.txt").write_text(log)


def replay(out: Path) -> None:
    """Rebuild archived contrasts before checking any manuscript values."""
    with tempfile.TemporaryDirectory() as folder:
        parent = Path(folder)
        work = parent / "work"
        records = work / "results"
        records.mkdir(parents=True)
        shutil.copytree(DATA / "paper_tables", parent / "data/paper_tables")
        source = DATA / "runs/v6/results"
        for f in source.glob("t0v*/*/t0_results/*.gz"):
            if (
                not f.relative_to(source)
                .parts[0]
                .startswith(("t0v16-", "t0v23-", "t0v24a-", "t0v24c-", "t0v8-c", "t0v29-"))
            ):
                continue
            if f.name != "t0_runs.csv.gz" and "t0v29-" not in str(f):
                continue
            target = records / f.relative_to(source).with_suffix("")
            target.parent.mkdir(exist_ok=True, parents=True)
            with gzip.open(f, "rb") as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
        for name, args in [
            ("v24", ["a"]),
            ("v24c", []),
            ("v23", ["results"]),
            ("v29", []),
        ]:
            command = [
                sys.executable,
                str(ROOT / f"code/analysis/analyze_{name}.py"),
                *args,
            ]
            with (out / f"replay_{name}.txt").open("w") as stream:
                subprocess.run(command, cwd=work, stdout=stream, check=True)
        for name in (
            "v24_blockA_contrasts.csv",
            "v24c_analysis.txt",
            "v29_readout.txt",
        ):
            received = (records / name).read_text().strip()
            reference = (DATA / "analysis_outputs" / name).read_text().strip()
            require(received == reference, f"Archived readout differs for {name}")
        shutil.copyfile(records / "v24_blockA_contrasts.csv", out / "v24.csv")
        shutil.copytree(records / "v23_analysis", out / "v23", dirs_exist_ok=True)
