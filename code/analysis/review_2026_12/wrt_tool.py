"""Inspect wrong-return-type decisions in the external generation cache."""

from pathlib import Path
import json
import glob
import os
import gzip
import sys
import pandas as pd
from harness_fns import load_fns

R = os.environ.get(
    "T0_CACHE_RESULTS", "results"
)  # folder with the cached generations (t0_cache), see README
rows = []
JOB = sys.argv[1]
ds = "humaneval" if "-he" in JOB else "mbpp"
for tag in [None]:
    g = load_fns(ds)
    HE = {t["task_id"]: t for t in g["HE"]}
    for d in glob.glob(f"{R}/{JOB}/*wrong_return_type/t0_cache"):
        cl = (
            json.load(
                gzip.open(
                    glob.glob(d.replace("/t0_cache", "/t0_results/tasks_and_claims.json.gz"))[0]
                )
            )
            if glob.glob(d.replace("/t0_cache", "/t0_results/tasks_and_claims.json.gz"))
            else None
        )
        res = glob.glob(
            os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "..",
                "..",
                "..",
                "data",
                "runs",
                "v6",
                "results",
                "",
            )
            + d.split("/results/")[1].replace("/t0_cache", "/t0_results/tasks_and_claims.json.gz")
        )
        cl = json.load(gzip.open(res[0]))
        items = cl.items() if isinstance(cl, dict) else [(x["task_id"], x) for x in cl]
        C = {k: v.get("claim", v) for k, v in items}
        imp = {
            json.loads(l)["key"]: json.loads(l) for l in open(d + "/implementer.jsonl") if l.strip()
        }
        for k, rec in imp.items():
            tid, arch = k.split("|")[0], k.split("|")[1]
            if arch != "A3":
                continue
            task = HE[tid]
            code = g["extract_code"](rec["text"])
            ex = g["docstring_examples"](task)
            has_call = any(c.replace(" ", "") == C[tid]["call"].replace(" ", "") for c, _ in ex)
            issues = g["examples_check_code"](task, code)
            pres = g["code_presence"](task, code, C[tid])[0]
            rows.append(
                dict(
                    key=k,
                    job=Path(d).parts[-3],
                    task_id=tid,
                    kind=C[tid]["exp_type"] + "->" + C[tid]["wrong_type"],
                    has_example_for_claim_call=has_call,
                    n_examples=len(ex),
                    impl_presence=pres,
                    ex_flag=len(issues) > 0,
                )
            )
pd.DataFrame(rows).to_csv(f"wrt_tool_A3_{JOB}.csv", index=False)
print("done", len(rows))
