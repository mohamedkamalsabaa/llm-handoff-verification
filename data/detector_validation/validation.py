"""Print agreement and detector accuracy from the original Set A workbooks."""

import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from reproduce.common import load
from reproduce.measure import ratings

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        out = Path(directory)
        ratings(out, load("t0v16-*"))
        for name in ("agreement.csv", "validation.csv"):
            print((out / name).read_text(encoding="utf-8"))
