"""Load the archived detector context without starting an inference backend."""

import os
import sys


def load_fns(dataset):
    src = open(
        os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..",
            "..",
            "harness",
            "exp_t0v16.py",
        )
    ).read()
    cut = src.index("# LLM backends")
    os.environ.update(
        T0_DATASET=dataset,
        T0_HUMANEVAL_JSON=os.path.abspath("he.json"),
        T0_MBPP_JSON=os.path.abspath("sanitized-mbpp.json"),
        T0_WORK="/tmp/t0w",
        T0_SPEC_VIS="none",
    )
    g = {"__name__": "harness"}
    exec(compile(src[:cut], "exp_t0v16_head", "exec"), g)
    return g
