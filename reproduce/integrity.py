"""Verify the distribution and reconstruct the chain of custody for the source archive."""

import csv
import gzip
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile

from .common import ROOT, require


def digest(data: bytes) -> str:
    """Compute the SHA-256 digest of the stored bytes, including compression headers."""
    return hashlib.sha256(data).hexdigest()


def local(name: str) -> Path:
    """Reject absolute paths and paths that escape the project directory."""
    file = (ROOT / name).resolve()
    require(file.is_relative_to(ROOT) and file.is_file(), f"Invalid path {name}")
    return file


def check_retry(name: str, raw: bytes) -> None:
    """Confirm the truncated record is a prefix of its complete, separately logged retry."""
    original = ROOT / name
    retry = local(re.sub(r"-mb-[12]/", "-mb-3/", name))
    full = gzip.decompress(retry.read_bytes())
    partial = gzip.decompress(raw)
    require(len(partial) == 93221 and full.startswith(partial), f"Retry mismatch {name}")
    require(len(json.loads(full)) == 299, "Incomplete MBPP task set")
    require(not (original.parent / "t0_runs.csv.gz").exists(), "Unexpected runs in a failed cell")
    with gzip.open(retry.parent / "t0_runs.csv.gz", "rt", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        ids = {(row["task_id"], row["arch"], row["seed"]) for row in reader}
        require(len(ids) == 3588 and reader.line_num == 3589, "Incomplete or duplicate MBPP retry")


def main():
    """Validate all distributed files and every original member, without opening pickles."""
    checked = set()
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        require(
            name not in checked and digest(local(name).read_bytes()) == expected,
            f"Failed checksum for {name}",
        )
        checked.add(name)
    source = ROOT / "provenance"
    with (source / "files.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len({r["path"] for r in rows}) == len(rows) == 2492, "Source inventory changed")
    retries = 0
    with ZipFile(source / "originals.zip") as original:
        expected = {r["path"] for r in rows if r["status"] != "preserved"}
        require(
            set(original.namelist()) == expected and len(original.namelist()) == len(expected),
            "Archive inventory changed",
        )
        for row in rows:
            name = row["path"]
            if row["current_sha256"]:
                require(name in checked, f"File omitted from release checksums {name}")
                data = local(name).read_bytes()
                require(digest(data) == row["current_sha256"], f"Working copy mismatch {name}")
            else:
                require(not (ROOT / name).exists(), f"Unexpected restored input {name}")
            if name in expected:
                data = original.read(name)
            require(
                len(data) == int(row["bytes"]) and digest(data) == row["sha256"],
                f"Source mismatch {name}",
            )
            if row["inspection"].startswith("REVIEW") and name.endswith("json.gz"):
                check_retry(name, data)
                retries += 1
    require(retries == 3, "Unexpected retry count")
    print(
        f"Verified {len(checked)} release files and {len(rows)} original inputs, including {retries} retries."
    )


if __name__ == "__main__":
    main()
