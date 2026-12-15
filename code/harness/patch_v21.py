"""Reconstruct the v21 source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "exp_t0v15.py"), "rb").read()
assert hashlib.md5(src).hexdigest().startswith("019bf23f"), "exp_t0v15.py changed"
s = src.decode()

BACKEND = '''class LlamaCppBackend:
    """v21: local llama-server (llama.cpp, GGUF Q4, 2xT4 layer split). Same chat-style call as VLLMBackend (system + user, thinking off).
    n_params = ACTIVE parameters (LLAMA_ACTIVE_PARAMS) so est_flops = 2 * N_active * tokens is right for MoE models too."""
    def __init__(self, model_id):
        import subprocess, urllib.request, atexit, threading
        from concurrent.futures import ThreadPoolExecutor
        self.gguf, self.bin = os.environ["LLAMA_GGUF"], os.environ["LLAMA_SERVER"]
        self.par = int(os.environ.get("LLAMA_PARALLEL", 4)); self.port = int(os.environ.get("LLAMA_PORT", 8080))
        self.kwargs = json.loads(os.environ.get("LLAMA_CHAT_KWARGS", '{"enable_thinking": false}'))
        self.n_params = float(os.environ["LLAMA_ACTIVE_PARAMS"]); self.n_empty = 0; self._lock = threading.Lock()
        env = dict(os.environ); env["LD_LIBRARY_PATH"] = os.path.dirname(self.bin) + ":" + env.get("LD_LIBRARY_PATH", "")
        cmd = [self.bin, "-m", self.gguf, "-ngl", "99", "-c", str(self.par * 8192), "--parallel", str(self.par), "--port", str(self.port), "--jinja", "-sm", "layer"]
        os.makedirs(WORK, exist_ok=True)
        self.proc = subprocess.Popen(cmd, env=env, stdout=open(os.path.join(WORK, "llama_server.log"), "w"), stderr=subprocess.STDOUT)
        atexit.register(self.close)
        self.url = f"http://127.0.0.1:{self.port}"
        for _ in range(360):
            if self.proc.poll() is not None: raise RuntimeError("llama-server exited: see llama_server.log")
            try: urllib.request.urlopen(self.url + "/health", timeout=3); break
            except Exception: time.sleep(5)
        else: raise RuntimeError("llama-server not ready after 30 min")
        self.pool = ThreadPoolExecutor(max_workers=self.par)
    def close(self):
        try: self.proc.terminate()
        except Exception: pass
        if self.n_empty: print("llamacpp: empty completions:", self.n_empty)
    def _post(self, msgs, r):
        import urllib.request
        body = json.dumps(dict(messages=msgs, temperature=TEMPERATURE, top_p=TOP_P, max_tokens=MAX_NEW, seed=int(r["gen_seed"]), chat_template_kwargs=self.kwargs)).encode()
        rq = urllib.request.Request(self.url + "/v1/chat/completions", body, {"Content-Type": "application/json"})
        return json.load(urllib.request.urlopen(rq, timeout=1800))
    def _one(self, r):
        import urllib.error
        err = None
        for attempt in range(3):
            try:
                try: o = self._post([{"role": "system", "content": SYS}, {"role": "user", "content": r["prompt"]}], r)
                except urllib.error.HTTPError as e:   # template without a system role: fold it into the user turn (as VLLMBackend does)
                    if e.code != 400: raise
                    o = self._post([{"role": "user", "content": SYS + "\\n\\n" + r["prompt"]}], r)
                txt = o["choices"][0]["message"].get("content") or ""
                if not txt.strip():
                    with self._lock: self.n_empty += 1
                u = o.get("usage", {})
                return dict(text=txt, prompt_tokens=int(u.get("prompt_tokens", 0)), completion_tokens=int(u.get("completion_tokens", 0)))
            except Exception as e:
                err = e; time.sleep(2 + 3 * attempt)
        raise RuntimeError("llama-server request failed: " + repr(err)[:300])
    def generate(self, reqs):
        return list(self.pool.map(self._one, reqs))
    def generate_one_timed(self, prompt):
        t0 = time.time(); o = self.generate([dict(prompt=prompt, gen_seed=12345)])[0]; return o, time.time() - t0

'''
a1 = "def estimate_params(cfg):"
assert s.count(a1) == 1
s = s.replace(a1, BACKEND + a1)
a2 = '    if STUB: return StubLLM(), "stub"\n    check_vram()\n'
assert s.count(a2) == 1
s = s.replace(
    a2,
    '    if STUB: return StubLLM(), "stub"\n    if os.environ.get("EXP_BACKEND") == "llamacpp": return LlamaCppBackend(MODEL_ID), "llamacpp"\n    check_vram()\n',
)
out = os.path.join(HERE, "exp_t0v21.py")
open(out, "w").write(s)
print("wrote exp_t0v21.py md5", hashlib.md5(s.encode()).hexdigest()[:8], "lines", s.count("\n"))
