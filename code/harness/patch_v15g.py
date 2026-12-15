"""Reconstruct the v15g source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

import sys

base, out = sys.argv[1], sys.argv[2]
src = open(base, encoding="utf-8").read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"anchor found {n}x: {old[:80]!r}"
    src = src.replace(old, new)


rep(
    "def estimate_params(cfg):",
    """class GeminiBackend:
    n_params = 1.0e12   # unknown for a hosted model; placeholder so FLOP columns are not used for this backend
    def __init__(self, model_id):
        import urllib.request, urllib.error, json as _j, re as _re
        self.ur, self.ue, self.j = urllib.request, urllib.error, _j
        self.base = os.environ.get("GEMINI_BASE", "https://generativelanguage.googleapis.com").rstrip("/")
        self.key = os.environ.get("GEMINI_API_KEY", "")
        if not self.key: raise RuntimeError("GEMINI_API_KEY is not set (attach the Kaggle Secret named GEMINI_API_KEY to this notebook)")
        self.min_gap = 60.0 / float(os.environ.get("GEMINI_RPM", "8")); self.last = 0.0; self.n_calls = 0; self.n_retry = 0
        names = self._models()
        if model_id in ("gemini-api", "gemini-auto"):
            cand = [n for n in names if "flash" in n and "lite" not in n and "preview" not in n and "image" not in n and "tts" not in n and "live" not in n and "thinking" not in n and "exp" not in n]
            def ver(n):
                m = _re.search(r"gemini-(\\d+(?:\\.\\d+)?)", n); return float(m.group(1)) if m else 0.0
            cand.sort(key=lambda n: (ver(n), -len(n)), reverse=True)
            pref = [x.strip() for x in os.environ.get("GEMINI_MODEL_PREF", "").split(",") if x.strip()]
            if pref: cand = [n for n in pref if n in names]
            if not cand: raise RuntimeError("no flash model found; available: " + ", ".join(names[:40]))
            self.model = None
            for n in cand[:8]:     # probe newest-first; skip models with free-tier quota 0 or no access (HTTP 404/429 'limit: 0')
                code, detail = self._probe(n)
                print(f"probe {n}: {code}" + ("" if code == 200 else " " + detail[:160].replace(chr(10), " ")), flush=True)
                if code == 200 or (code == 429 and "limit: 0" not in detail): self.model = n; break
                time.sleep(6)
            if self.model is None: raise RuntimeError("no usable flash model on this key; candidates tried: " + ", ".join(cand[:8]))
        else:
            self.model = model_id.split("/")[-1]
            if names and self.model not in names: raise RuntimeError(f"model {self.model} not available; available: " + ", ".join(names[:40]))
        print("Gemini backend: model =", self.model, "| rpm =", os.environ.get("GEMINI_RPM", "8"), "| models seen:", len(names), flush=True)
        self.no_think = True
    def _req(self, url, body=None):
        data = None if body is None else self.j.dumps(body).encode()
        rq = self.ur.Request(url, data=data, headers={"x-goog-api-key": self.key, "Content-Type": "application/json"})
        return self.j.loads(self.ur.urlopen(rq, timeout=120).read().decode())
    def _probe(self, name):
        body = {"contents": [{"role": "user", "parts": [{"text": "Reply with the single word OK."}]}], "generationConfig": {"maxOutputTokens": 64, "temperature": 0}}
        try: self._req(f"{self.base}/v1beta/models/{name}:generateContent", body); return 200, ""
        except self.ue.HTTPError as e:
            try: return e.code, e.read().decode()
            except Exception: return e.code, ""
        except Exception as e: return 0, type(e).__name__
    def _models(self):
        try:
            r = self._req(self.base + "/v1beta/models?pageSize=200")
            return [m["name"].split("/")[-1] for m in r.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
        except Exception as e:
            print("model list failed:", type(e).__name__, str(e)[:200]); return []
    def _one(self, prompt, seed):
        gc = {"temperature": TEMPERATURE, "topP": TOP_P, "maxOutputTokens": MAX_NEW, "seed": int(seed) % 2**31}
        for attempt in range(8):
            if self.no_think: gc["thinkingConfig"] = {"thinkingBudget": 0}
            else: gc.pop("thinkingConfig", None)
            body = {"systemInstruction": {"parts": [{"text": SYS}]}, "contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": gc}
            wait = self.min_gap - (time.time() - self.last)
            if wait > 0: time.sleep(wait)
            self.last = time.time()
            try:
                r = self._req(f"{self.base}/v1beta/models/{self.model}:generateContent", body); self.n_calls += 1
                c = (r.get("candidates") or [{}])[0]; parts = (c.get("content") or {}).get("parts") or []
                txt = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                u = r.get("usageMetadata", {})
                return dict(text=txt, prompt_tokens=int(u.get("promptTokenCount", len(prompt) // 4)), completion_tokens=int(u.get("candidatesTokenCount", len(txt) // 4)))
            except self.ue.HTTPError as e:
                detail = ""
                try: detail = e.read().decode()[:300]
                except Exception: pass
                if e.code == 400 and self.no_think and "thinking" in detail.lower():   # model does not accept a thinking budget -> retry without it
                    self.no_think = False; continue
                if e.code in (429, 500, 502, 503, 504):
                    self.n_retry += 1; back = min(300, 15 * (2 ** attempt)); print(f"HTTP {e.code}, retry {attempt + 1}/8 in {back}s" + (" | " + detail[:900].replace(chr(10), " ") if attempt == 0 else ""), flush=True)
                    if e.code == 429 and "perday" in detail.lower().replace(" ", "").replace("_", ""): raise RuntimeError("daily quota exhausted: " + detail[:700].replace(chr(10), " "))
                    time.sleep(back); continue
                raise RuntimeError(f"Gemini HTTP {e.code}: {detail}")
            except Exception as e:
                self.n_retry += 1; print("request error:", type(e).__name__, str(e)[:120], flush=True); time.sleep(10)
        raise RuntimeError("Gemini: too many retries")
    def generate(self, reqs):
        return [self._one(r["prompt"], r["gen_seed"]) for r in reqs]
    def generate_one_timed(self, prompt):
        t0 = time.time(); o = self.generate([dict(prompt=prompt, gen_seed=12345)])[0]; return o, time.time() - t0

def estimate_params(cfg):""",
)
rep(
    '    if STUB: return StubLLM(), "stub"\n    check_vram()',
    '    if STUB: return StubLLM(), "stub"\n    if MODEL_ID.startswith("gemini"): return GeminiBackend(MODEL_ID), "gemini-api"\n    check_vram()',
)
open(out, "w", encoding="utf-8").write(src)
print("wrote", out, len(src))
