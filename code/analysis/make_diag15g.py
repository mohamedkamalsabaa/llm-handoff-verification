"""Prepare the follow-up diagnostics for the framing comparison."""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
USER, SLUG = "acct2", "t0v15g-gemini"
CODE = r"""# %%
import json, time, urllib.request, urllib.error
from kaggle_secrets import UserSecretsClient
KEY = UserSecretsClient().get_secret("GEMINI_API_KEY"); BASE = "https://generativelanguage.googleapis.com"
def call(url, body=None):
    rq = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(rq, timeout=60).read().decode())
ms = call(BASE + "/v1beta/models?pageSize=200")["models"]
names = [m["name"].split("/")[-1] for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])]
print("ALL generateContent models:", len(names)); print(", ".join(names))
cand = [n for n in names if (("flash" in n) or ("gemma" in n) or ("pro" in n)) and not any(x in n for x in ("image", "tts", "live", "embedding", "audio", "robotics", "computer"))]
print("\nCANDIDATES:", len(cand)); 
for n in cand[:16]:
    body = {"contents": [{"role": "user", "parts": [{"text": "Reply with the single word OK."}]}], "generationConfig": {"maxOutputTokens": 8, "temperature": 0}}
    try:
        r = call(f"{BASE}/v1beta/models/{n}:generateContent", body); t = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        print(f"[OK ] {n}: {t.strip()[:20]!r}")
    except urllib.error.HTTPError as e:
        d = e.read().decode().replace(KEY, "***")
        print(f"[{e.code}] {n}: {d[:420].replace(chr(10), ' ')}")
    except Exception as e: print(f"[ERR] {n}: {type(e).__name__} {str(e)[:100]}")
    time.sleep(13)
"""
d = os.path.join(HERE, "jobs", SLUG)
os.makedirs(d, exist_ok=True)
py = os.path.join(d, SLUG + ".py")
open(py, "w").write(CODE)
subprocess.run(
    [
        sys.executable,
        os.path.join(ROOT, "py2nb_plain.py"),
        py,
        os.path.join(d, SLUG + ".ipynb"),
    ],
    check=True,
    capture_output=True,
)
print("built diag notebook", d)
