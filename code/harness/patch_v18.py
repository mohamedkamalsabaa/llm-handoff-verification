"""Reconstruct the v18 source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

import sys

base, out = sys.argv[1], sys.argv[2]
src = open(base, encoding="utf-8").read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"anchor found {n}x (expected {count}): {old[:90]!r}"
    src = src.replace(old, new)


# 1. resume loader: same-tag only
rep(
    """    for f in glob.glob("/kaggle/input/**/t0_cache/*.jsonl", recursive=True):
        dst = os.path.join(CACHE, os.path.basename(f))""",
    """    _tag = os.environ.get("RUN_TAG")
    _pat = f"/kaggle/input/**/{_tag}/t0_cache/*.jsonl" if _tag else "/kaggle/input/**/t0_cache/*.jsonl"   # v18: same-tag caches only
    for f in glob.glob(_pat, recursive=True):
        dst = os.path.join(CACHE, os.path.basename(f))""",
)

# 2. sandbox: configurable limits + env
rep(
    "resource.setrlimit(resource.RLIMIT_AS, (3 * 1024**3, 3 * 1024**3))",
    "import os as _os; _gb = float(_os.environ.get('T0_AS_GB', '3')); resource.setrlimit(resource.RLIMIT_AS, (int(_gb * 1024**3), int(_gb * 1024**3)))",
)
rep(
    "resource.setrlimit(resource.RLIMIT_CPU, (10, 10))",
    "_cs = int(_os.environ.get('T0_CPU_S', '10')); resource.setrlimit(resource.RLIMIT_CPU, (_cs, _cs))",
)
rep(
    "def run_py(src, timeout=15):",
    'def run_py(src, timeout=int(os.environ.get("T0_RUN_TIMEOUT", 15))):',
)
rep(
    "r = subprocess.run([sys.executable, p], cwd=d, capture_output=True, text=True, timeout=timeout)",
    'r = subprocess.run([sys.executable, p], cwd=d, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, MPLBACKEND="Agg", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONHASHSEED="0"))',
)

# 3. BCB loader
rep(
    """DATASET = os.environ.get("T0_DATASET", "humaneval")
HE = load_mbpp() if DATASET == "mbpp" else load_humaneval()""",
    """def load_bcb():
    # frozen, validated BigCodeBench-Hard subset (see bcb_prepare.py): list of dicts with task_id, prompt, entry_point, canonical_solution, test
    return json.load(open(os.environ["T0_BCB_JSON"]))

DATASET = os.environ.get("T0_DATASET", "humaneval")
HE = load_bcb() if DATASET == "bcb" else (load_mbpp() if DATASET == "mbpp" else load_humaneval())""",
)

# 4. task selection on BCB (no literal asserts)
rep(
    '    elig = [t for t in HE if parse_asserts(t["test"])]',
    '    elig = list(HE) if DATASET == "bcb" else [t for t in HE if parse_asserts(t["test"])]',
)
open(out, "w", encoding="utf-8").write(src)
print("wrote", out, len(src))
