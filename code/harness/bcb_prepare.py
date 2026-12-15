"""Select BigCodeBench tasks under the specified dependency constraints."""

import os
import sys
import json
import re
import ast
import time
import subprocess
import tempfile

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
rows = None
used = None
if os.environ.get("BCB_ROWS_JSON"):  # local logic test with hand-made rows
    rows = json.load(open(os.environ["BCB_ROWS_JSON"]))
    used = "local-fixture"
else:
    from datasets import load_dataset

    for split in ("v0.1.4", "v0.1.3", "v0.1.2"):
        try:
            rows = [dict(r) for r in load_dataset("bigcode/bigcodebench-hard", split=split)]
            used = split
            break
        except Exception as e:
            print("split", split, "failed:", type(e).__name__, str(e)[:120])
assert rows, "could not load bigcode/bigcodebench-hard"
print("loaded", len(rows), "tasks from split", used)

PRELUDE = r"""
import sys, os, resource
try:
    resource.setrlimit(resource.RLIMIT_AS, (6 * 1024**3, 6 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
except Exception: pass
def _no_net(event, args):
    if event.startswith("socket.") or event in ("urllib.Request",):
        raise PermissionError("network disabled in sandbox")
sys.addaudithook(_no_net)
"""
CHECK = """

def check(candidate):
    import unittest, sys, io
    _suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules["__main__"])
    _res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(_suite)
    assert _suite.countTestCases() > 0 and _res.wasSuccessful(), "unit tests failed"
"""


def run_py(src, timeout=60):
    """Evaluate candidate code in a subprocess. A timeout alone provides no security boundary."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "prog.py")
        open(p, "w").write(PRELUDE + "\n" + src)
        t0 = time.time()
        try:
            r = subprocess.run(
                [sys.executable, p],
                cwd=d,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=dict(
                    os.environ,
                    MPLBACKEND="Agg",
                    OPENBLAS_NUM_THREADS="1",
                    OMP_NUM_THREADS="1",
                    PYTHONHASHSEED="0",
                ),
            )
            return r.returncode, r.stdout[-1500:], r.stderr[-1500:], time.time() - t0
        except subprocess.TimeoutExpired:
            return -9, "", "TIMEOUT", time.time() - t0


kept, dropped = [], {}
for r in rows:
    tid = r["task_id"]
    prompt = r["complete_prompt"].rstrip("\n") + "\n"
    test = re.sub(r"^\s*unittest\.main\(.*\)\s*$", "", r["test"], flags=re.M)
    test = re.sub(r"^if __name__ == .__main__.:\s*$", "", test, flags=re.M)
    rec = dict(
        task_id=tid.replace("BigCodeBench/", "Bcb/"),
        prompt=prompt,
        entry_point=r["entry_point"],
        canonical_solution=r["canonical_solution"],
        test=test + CHECK,
        libs=r.get("libs"),
    )
    try:
        ast.parse(prompt + "    pass\n")
        ast.parse(rec["test"])
    except SyntaxError as e:
        dropped[tid] = "syntax: " + str(e)[:60]
        continue
    full = prompt + r["canonical_solution"]
    ok_runs = []
    for _ in range(2):
        rc, o, e, dt = run_py(
            prompt
            + "\n    pass\n\n"
            + full
            + "\n\n"
            + rec["test"]
            + f"\ncheck({rec['entry_point']})\n"
        )
        ok_runs.append((rc == 0, dt, (e.strip().splitlines() or [""])[-1][:100]))
    if all(x[0] for x in ok_runs):
        rec["canonical_s"] = round(max(x[1] for x in ok_runs), 2)
        kept.append(rec)
    else:
        dropped[tid] = ok_runs[0][2] if not ok_runs[0][0] else ok_runs[1][2]
    print(
        tid,
        "KEEP" if tid.replace("BigCodeBench/", "Bcb/") in [k["task_id"] for k in kept] else "drop",
        flush=True,
    )
json.dump(kept, open(os.path.join(out, "bcb_tasks.json"), "w"))
json.dump(
    dict(split=used, n_loaded=len(rows), n_kept=len(kept), dropped=dropped),
    open(os.path.join(out, "bcb_prepare_report.json"), "w"),
    indent=1,
)
print("kept", len(kept), "of", len(rows))
