"""Check the original real path protocol against its historical fixtures.

These fixture-dependent checks are separate from the portable tests in tests/.
"""

import os
import sys
import time

exp = sys.argv[1]
os.environ["T0_STUB"] = "0"
src = open(exp, encoding="utf-8").read()
fake = '''class _FakeVLLM:
    def __init__(self): self.s = StubLLM(); self.n_params = 7.6e9
    def generate(self, reqs): return self.s.generate(reqs)
    def generate_one_timed(self, prompt):
        t0 = time.time(); o = dict(text="x", prompt_tokens=len(prompt) // 4, completion_tokens=50); return o, time.time() - t0 + 0.01 * (1 + len(prompt) % 7)
LLM_, BACKEND = _FakeVLLM(), "fake-vllm"'''
assert src.count("LLM_, BACKEND = make_backend()") == 1
src = src.replace("LLM_, BACKEND = make_backend()", fake)
g = {"__name__": "__main__"}
exec(compile(src, exp, "exec"), g)
print("REAL-PATH TEST OK | latency model:", g["LAT"])
