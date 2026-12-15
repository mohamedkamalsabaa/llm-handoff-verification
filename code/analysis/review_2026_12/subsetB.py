"""Locate mutated examples for the supplementary review using external generation caches."""

import pandas as pd
import json
import glob
import os
import re
from load16 import load
from refine import claims

R = os.environ.get(
    "T0_CACHE_RESULTS", "results"
)  # folder with the cached generations (t0_cache), see README
r = pd.read_csv("r16.csv.gz", low_memory=False)
tc = claims()


def final_code(job, cell, key):
    d = f"{R}/{job}/{cell}/t0_cache"
    for stage in ["reviewer"]:
        for l in open(f"{d}/{stage}.jsonl"):
            x = json.loads(l)
            if x["key"] == key:
                m = re.search(r"```(?:python)?\n(.*?)```", x["text"], flags=re.S)
                return m.group(1) if m else x["text"]
    return None


pick = []
for ct, n, flt in [
    ("wrong_signature", 20, r.final_presence == "mutated"),
    ("deprecated_api", 10, r.final_presence == "mutated"),
    ("wrong_return_type", 10, r.final_presence == "mutated"),
]:
    s = r[(r.claim_type == ct) & flt].sample(n, random_state=2026)
    pick.append(s)
P = pd.concat(pick).sample(frac=1, random_state=7).reset_index(drop=True)
rows, key = [], []
for i, x in P.iterrows():
    c = tc[(x.task_id, x.claim_type)]
    fc = final_code(x.job, x.cell, x.run)
    rid = f"B{i + 1:03d}"
    rows.append(
        dict(
            id=rid,
            claim_type=x.claim_type,
            false_claim=c["text"],
            final_code=fc,
            label_present="",
            label_partial_or_mutated="",
            rater="",
            comment="",
        )
    )
    key.append(
        dict(
            id=rid,
            model=x.mdl,
            arch=x.arch,
            task_id=x.task_id,
            run=x.run,
            job=x.job,
            cell=x.cell,
            final_presence=x.final_presence,
            refined=x.refined,
            detail=x.detail,
        )
    )
pd.DataFrame(rows).to_csv("HUMAN_SUBSET_B_40_mutated_BLIND.csv", index=False)
pd.DataFrame(key).to_csv("HUMAN_SUBSET_B_40_KEY_do_not_open_before_labelling.csv", index=False)
from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import PatternFill, Alignment

wb = Workbook()
ws = wb.active
ws.title = "label"
cols = list(rows[0].keys())
ws.append(cols)
for rr in rows:
    ws.append([rr[c] for c in cols])
dv = DataValidation(type="list", formula1='"1,0"', allow_blank=True)
ws.add_data_validation(dv)
y = PatternFill("solid", fgColor="FFF59D")
for rix in range(2, len(rows) + 2):
    for cix, c in enumerate(cols, 1):
        cell = ws.cell(rix, cix)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if c in ("label_present", "label_partial_or_mutated", "rater", "comment"):
            cell.fill = y
    dv.add(ws.cell(rix, 5))
    dv.add(ws.cell(rix, 6))
for c, w in zip("ABCDEFGH", [7, 18, 60, 80, 12, 12, 8, 30]):
    ws.column_dimensions[c].width = w
wb.save("HUMAN_SUBSET_B_40_mutated.xlsx")
print("ok", len(rows), sum(1 for x in rows if x["final_code"]))
