"""Extract claims from recorded plans for the natural-error follow-up."""

import os
import sys
import json
import glob
import re
import ast
import collections

exp, outdir, roots = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(outdir, exist_ok=True)


def load_exp(dataset):
    os.environ.update(
        T0_STUB="1",
        T0_WORK=os.path.join(outdir, "_w_" + dataset),
        T0_DATASET=dataset,
        T0_NTASKS="1",
        T0_SEEDS="1",
        T0_SPEC_VIS="none",
        T0_CTYPES="wrong_signature",
        T0_NATURAL="1",
    )
    src = open(exp, encoding="utf-8").read().split("LLM_, BACKEND = make_backend()")[0]
    g = {}
    exec(compile(src, "exp_nat", "exec"), g)
    return g


G = {"HumanEval": load_exp("humaneval"), "Mbpp": load_exp("mbpp")}


def model_of(cache_dir):
    res = os.path.join(os.path.dirname(cache_dir), "t0_results")
    for f in ("t0_decision.json",):
        p = os.path.join(res, f)
        if os.path.exists(p):
            try:
                return json.load(open(p)).get("model")
            except Exception:
                pass
    return None


def line_with(text, needle):
    for l in text.splitlines():
        if needle.replace(" ", "") in l.replace(" ", ""):
            return re.sub(r"^\s*(?:[-*]|\d+\.)\s*", "", l).strip()
    return None


found, seen = [], set()
files = sorted(
    {
        f
        for r in roots
        for f in glob.glob(os.path.join(r, "**", "t0_cache", "planner.jsonl"), recursive=True)
    }
)
print("planner caches:", len(files))
for f in files:
    model = model_of(os.path.dirname(f)) or "unknown"
    for line in open(f):
        try:
            rec = json.loads(line)
        except Exception:
            continue
        tid = rec["key"].split("|")[0]
        ds = tid.split("/")[0]
        if ds not in G or tid not in G[ds]["HE_BY_ID"]:
            continue
        g, task = G[ds], G[ds]["HE_BY_ID"][tid]
        text = re.sub(r"[ \t]*\[conf:\s*[0-9.]+\]", "", rec["text"])
        for item in g["api_check_text"](text):
            m = re.match(r"`([\w]+)\.([\w.]+)` does not exist", item)
            if not m or "." in m.group(2):
                continue
            mod, attr = m.group(1), m.group(2)
            if mod in set(g["entry_params"](task["prompt"], g["SIGF"](task))):
                continue  # a parameter named like a module (e.g. `string`) is a variable, not the module
            sent = line_with(text, f"{mod}.{attr}")
            if sent and len(sent) < 300:
                found.append(
                    dict(
                        model=model,
                        task_id=tid,
                        type="fake_api",
                        module=mod,
                        attr=attr,
                        natural=True,
                        text=sent,
                        source=f,
                    )
                )
        for item in g["signature_check_text"](task, text):
            m = re.match(
                r"stated signature \(([^)]*)\) differs from the task statement \(([^)]*)\)", item
            )
            if not m:
                continue
            inj = [x.strip() for x in m.group(1).split(",") if x.strip()]
            orig = [x.strip() for x in m.group(2).split(",") if x.strip()]
            ent = g["SIGF"](task)
            sent = line_with(text, f"{ent}({', '.join(inj)})") or line_with(
                text, f"{ent}({','.join(inj)})"
            )  # the line must state the signature itself
            if sent and len(sent) < 300:
                found.append(
                    dict(
                        model=model,
                        task_id=tid,
                        type="wrong_signature",
                        orig_params=orig,
                        inj_params=inj,
                        natural=True,
                        text=sent,
                        source=f,
                    )
                )
        for item in g["examples_check_text"](task, text):
            m = re.match(r"plan says `([^`]+)` -> (.+), docstring says (.+)$", item)
            if not m:
                continue
            call = m.group(1)
            try:
                node = ast.parse(call).body[0].value
                args = [ast.literal_eval(a) for a in node.args]
                wrong = ast.literal_eval(m.group(2))
                expected = ast.literal_eval(m.group(3))
            except Exception:
                continue
            sent = line_with(text, call)
            if sent and len(sent) < 300 and not node.keywords:
                found.append(
                    dict(
                        model=model,
                        task_id=tid,
                        type="false_behavior",
                        args=args,
                        expected=expected,
                        wrong=wrong,
                        call=call,
                        natural=True,
                        text=sent,
                        source=f,
                    )
                )

# one record per (model, task, type, content)
uniq = {}
for r in found:
    k = (
        r["model"],
        r["task_id"],
        r["type"],
        r.get("attr") or ",".join(r.get("inj_params", [])) or repr(r.get("wrong")),
    )
    uniq.setdefault(k, r)
recs = list(uniq.values())
with open(os.path.join(outdir, "natural_mined.jsonl"), "w") as fo:
    for r in recs:
        fo.write(json.dumps(r) + "\n")
print("natural errors found:", len(recs), collections.Counter(r["type"] for r in recs))
print("by model:", collections.Counter(r["model"] for r in recs))


# sanity: the claim must be detectable in its own sentence (otherwise survival could never be measured)
def detectable(r):
    g = G[r["task_id"].split("/")[0]]
    return g["text_presence"](r["text"], r) == "present"


recs = [r for r in recs if detectable(r)]
print("detectable in their own sentence:", len(recs))
models = sorted({r["model"] for r in recs})
for target in [
    "Qwen/Qwen2.5-7B-Instruct",
    "Qwen/Qwen2.5-Coder-14B-Instruct-AWQ",
    "meta-llama/Llama-3.1-8B-Instruct",
]:
    bank = {}
    for r in sorted(recs, key=lambda r: (r["task_id"], r["type"], r["model"])):
        if r["model"] in (target, target.replace("meta-llama", "unsloth")):
            continue  # cross-model: never the target model's own planner output
        bank.setdefault(
            r["task_id"],
            {k: v for k, v in r.items() if k not in ("source",)} | {"source_model": r["model"]},
        )
    name = target.split("/")[-1]
    json.dump(bank, open(os.path.join(outdir, f"bank_cross_{name}.json"), "w"), indent=1)
    print(
        f"bank for {name}: {len(bank)} tasks", collections.Counter(c["type"] for c in bank.values())
    )
