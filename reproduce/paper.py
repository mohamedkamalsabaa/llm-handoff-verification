"""Read the numerical exhibits of manuscript (4) without relying on LaTeX line numbers.

The optional command checks local copies of the PDF against the bundled numerical
transcription. The extraction is deliberately specific to this layout. A different
document must be reviewed before its figures can be compared on the same axes.
"""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from .common import CLAIMS, MODELS, ROOT, require

EXHIBITS = ROOT / "manuscript"
DIGEST = "73ab4744413c9684d57242ec38c9eb02014964d053deeb070784b5671ba656b7"
PAGES = {
    2: 12,
    3: 16,
    4: 18,
    5: 19,
    6: 21,
    7: 22,
    8: 24,
    9: 25,
    10: 27,
    11: 28,
    12: 29,
    13: 29,
    14: 30,
}
COUNTS = [7, 84, 63, 98, 21, 18, 105, 12, 108, 75, 60, 27, 12]
FIELDS = {
    2: "tokens",
    3: "A1 A2 A3 A4",
    4: "A1-A3 low1 high1 A2-A3 low2 high2 A4-A3 low4 high4",
    5: "initial_A1 additional_A1 initial low1 high1 additional low2 high2 pooled low3 high3 difference low4 high4",
    6: "clean_A1 clean_A3 tokens_A1 tokens_A3 TFLOP_A3 survival_A1 survival_A3",
    7: "hidden_A1 visible_A1 visible_A3 visible_difference low high",
    8: "plan implementation checked_code final",
    9: "Qwen Coder Llama pooled",
    10: "single_plain single_hedge single_slot single_both two_plain two_hedge two_slot two_both late_plain late_hedge late_slot late_both",
    11: "A1 A2 A3 A4 A1-A3",
    12: "A1 A2 A3 A4 A1-A3",
    13: "A1 A2 A3 A4 A1-A2 A1-A3 A1-A4 min_edit max_edit",
    14: "natural template difference",
}


def numeric(text):
    """Accept signed decimals and integer thousands, excluding numbers in model names."""
    return re.findall(r"[+-]?\d+(?:\.\d+)?", text.replace("−", "-").replace(",", ""))


def extract_tables(pages):
    """Parse selected printed fields, retaining each table's ordering and missing cells."""
    rows = {}
    for t, p in PAGES.items():
        lines = pages[p - 1].splitlines()
        start = next(i for i, s in enumerate(lines) if s.strip().startswith(f"Table {t} "))
        body = []
        for line in lines[start + 1 :]:
            if not line.strip() and body and not body[-1]:
                break
            body.append(" ".join(line.split()).replace("−", "-"))
        group = []
        model = None
        claim = None
        for line in body:
            if not line:
                continue
            if t == 2:
                if re.search(r" (direct|indirect|\(code\)) \d+$", line):
                    group.append([list(CLAIMS)[len(group)], line.split()[-1]])
            elif t == 3:
                if " 450 " in line:
                    name, rates = line.split(" 450 ")
                    group.append([name, MODELS[len(group) // 7], *rates.split()])
            elif t in (4, 5, 7):
                name = next((name for name in CLAIMS if line.startswith(name + " ")), None)
                if not name:
                    continue
                rest = line[len(name) :]
                intervals = re.findall(r"[+-]?\d+\.\d+ \[[^]]+\]", rest)
                if t == 4:
                    require(len(intervals) == 3, "Expected three contrasts")
                    group.append([name, *intervals])
                elif t == 5:
                    group.append([name, *rest.split()[:2], *intervals])
                else:
                    group.append([name, *rest.split()[:3], *intervals])
            elif t in (6, 10):
                if line.startswith(("Qwen", "Llama", "Coder", "Gemma", "gpt-")):
                    model, *values = (
                        line.replace(" to ", " ")
                        .replace("Gemma 4 12B", "Gemma_4_12B")
                        .replace(",", "")
                        .split()
                    )
                    group.append([model.replace("_", " "), *values])
            elif t == 8:
                m = re.fullmatch(r"(?:(.+) )?(A[1-4]) (.+)", line)
                if m:
                    claim = m[1] or claim
                    group.append([claim, m[2], *m[3].replace("– ", "").split()])
            elif t == 9 and re.match(r"^A[1-3] ", line):
                group.append([line[:2], *re.findall(r"([+-]?\d+\.\d+) \[", line)])
            elif t in (11, 12):
                if "[" not in line or "95%" in line:
                    continue
                *prefix, a, b, c, d, delta = line.split(" [")[0].split()
                if (
                    prefix[0] == "Pooled"
                    or len(prefix) == 1
                    and prefix[0].startswith(("Qwen", "Llama", "Coder"))
                ):
                    model = prefix[-1]
                    name = "Pooled"
                else:
                    if prefix[0].startswith(("Qwen", "Coder", "Llama")):
                        model = prefix.pop(0)
                    name = " ".join(prefix)
                group.append([model, name, a, b, c, d, delta])
            elif t == 13 and line.startswith(("Qwen", "Llama", "Coder")):
                group.append(
                    [line.split()[0], *numeric(re.sub(r"\[[^]]+\]", "", line.split(" ", 1)[1]))]
                )
            elif t == 14 and re.match(r"^A[1-4] ", line):
                group.append(line.split(" [")[0].split())
        rows[str(t)] = group
    return rows


def read_figures(pages, pdf):
    """Read percentage labels and recover marker centers from the four symbol geometries."""
    import fitz

    rates = re.findall(r"(\d+)%\s+(\d+)%", pages[16].split("Fig. 2")[0])
    require(len(rates) == 12, "Figure 2 count")
    fig2 = [
        [c, m, *map(int, rates[3 * i + j])]
        for i, c in enumerate(["One claim", "Two claims", "Three claims", "Two + slot"])
        for j, m in enumerate(["Qwen 7B", "Coder 14B", "Llama 8B"])
    ]
    with fitz.open(pdf) as doc:
        rects = [
            x["rect"]
            for x in doc[21].get_drawings()
            if x["fill"] and x["rect"].y0 < 265 and 3 < x["rect"].width < 9
        ]
    require(len(rects) == 12, "Figure 3 marker count")
    fig3 = []
    # PDF coordinates increase downwards. Triangle centroids lie one third of
    # the vertical span from the base. Axis limits are 1,000–5,000 and 0–90%.
    for i, r in enumerate(rects):
        x = 1000 + 4000 * ((r.x0 + r.x1) / 2 - 201.32292) / (465.08508 - 201.32292)
        y = (
            90
            * (257.65585 - r.y0 - r.height * [0.5, 2 / 3, 0.5, 1 / 3][i % 4])
            / (257.65585 - 78.443405)
        )
        fig3.append([MODELS[i // 4], f"A{i % 4 + 1}", round(x), round(y, 1)])
    return fig2, fig3


def extract(pdf):
    """Tie the interpretation of chart symbols and table headers to one PDF revision."""
    require(
        hashlib.sha256(pdf.read_bytes()).hexdigest() == DIGEST,
        "This PDF differs from manuscript (4)",
    )
    pages = (
        subprocess.check_output(["pdftotext", "-layout", str(pdf.resolve()), "-"])
        .decode()
        .split("\f")
    )
    a, b = read_figures(pages, pdf)
    intervals = {}
    for t, n in [(9, 12), (11, 15), (12, 12), (13, 9), (14, 4)]:
        page = pages[PAGES[t] - 1].split(f"Table {t} ", 1)[1].replace("−", "-")
        pairs = re.findall(r"\[([+\-]?\d+\.\d+),\s*([+\-]?\d+\.\d+)\]", page)
        require(len(pairs) >= n, f"Incomplete interval set for Table {t}")
        intervals[str(t)] = [list(map(float, pair)) for pair in pairs[:n]]
    return dict(
        sha256=DIGEST, tables=extract_tables(pages), figure2=a, figure3=b, intervals=intervals
    )


def exhibits():
    """Load the transcription independently of the statistical estimators."""
    return json.loads((EXHIBITS / "exhibits.json").read_text(encoding="utf-8"))


class Ledger:
    """Align the numerical output with named manuscript rows and reject partial coverage."""

    def __init__(self):
        self.tables = exhibits()["tables"]
        self.rows = []

    def items(self, t):
        """Yield the label and cells for each printed row."""
        for row in self.tables[str(t)]:
            size = 2 if t in (3, 8, 11, 12) else 1
            yield " / ".join(row[:size]), row

    def check(self, t, key, printed, values, digits=1, offset=0):
        """Apply rounding only after computing a contrast from unrounded observations."""
        nums = list(map(float, numeric(printed)))
        fields = FIELDS[t].split()
        if t == 8 and key.endswith("A1"):
            fields.remove("checked_code")
        require(
            len(nums) == len(values) and offset + len(nums) <= len(fields),
            f"Unexpected width at {key}",
        )
        for field, value, reading in zip(fields[offset:], values, nums):
            rounded = float(np.round(value, digits))
            self.rows.append([t, PAGES[t], key, field, reading, value, rounded, reading == rounded])

    def save(self, out):
        """Write a diagnostic ledger even when a value fails the comparison."""
        df = pd.DataFrame(
            self.rows, columns="table page row field printed computed rounded match".split()
        )
        df.to_csv(out / "ledger.csv", index=False)
        summary = df.groupby("table").match.agg(["size", "sum"])
        summary.to_csv(out / "coverage.csv")
        require(not df.duplicated(["table", "row", "field"]).any(), "Duplicate manuscript field")
        require(
            summary.index.tolist() == list(PAGES) and summary["size"].tolist() == COUNTS,
            "Incomplete coverage",
        )
        require(df.match.all(), "See unmatched fields in ledger.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    require(extract(parser.parse_args().pdf) == exhibits(), "PDF transcription mismatch")
    print("The supplied PDF, selected table fields and figure inputs match.")
