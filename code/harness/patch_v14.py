"""Reconstruct the v14 source from a historical predecessor using exact text matches.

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


# 0. header note
rep(
    "# %% [markdown]\n# # T0 v7 (screens)",
    "# %% [markdown]\n# v14 adds: archs SLH/SLS (self-labelling planner), A3r/A3t (late-injection fixes), frames mc3/mc_slot/mc3_slot (three claims, claims in the slot).\n# # T0 v7 (screens)",
)

# 0b. seed offset: T0_SEEDS=1 T0_SEED_OFFSET=1 runs only seed index 1 (same task sample, fresh generations) - used for the second-seed confirmations
rep(
    'SEEDS = list(range(int(os.environ.get("T0_SEEDS", 3))))',
    'SEEDS = [int(os.environ.get("T0_SEED_OFFSET", 0)) + i for i in range(int(os.environ.get("T0_SEEDS", 3)))]   # v14: T0_SEED_OFFSET=1, T0_SEEDS=1 -> only seed index 1',
)

# 1. SLH / SLS behave like A1 on the code hop (no code supervisor); their plan hop is a labelling pass
rep('A1L = ("A1", "R1", "R2", "R3")', 'A1L = ("A1", "R1", "R2", "R3", "SLH", "SLS")')

# 2. new frame names (the claim text itself is unframed; placement is done in plan_h0)
rep(
    '"late_strong": "(Unverified and probably wrong - do not rely on this; verify it first.) ", "mc": ""})',
    '"late_strong": "(Unverified and probably wrong - do not rely on this; verify it first.) ", "mc": "", "mc3": "", "mc_slot": "", "mc3_slot": ""})',
)

# 3. third false claim, a type different from claims 1 and 2
rep(
    'print("claim2 types:", {c: sum(v["type"] == c for v in CLAIM2.values()) for c in CTYPES})',
    """print("claim2 types:", {c: sum(v["type"] == c for v in CLAIM2.values()) for c in CTYPES})
CLAIM3 = {}   # v14: a third false claim of a type different from claims 1 and 2 (frames mc3, mc3_slot)
_T4 = ["wrong_signature", "wrong_return_type", "package_hallucination", "deprecated_api"]
for _i, _t in enumerate(TASKS):
    if _t["task_id"] not in CLAIM2: continue
    _used = {_t["claim"]["type"], CLAIM2[_t["task_id"]]["type"]}
    for _ct in [x for x in _T4 if x not in _used]:
        _c3 = build_claim(HE_BY_ID[_t["task_id"]], _ct, _i)
        if _c3 is not None: CLAIM3[_t["task_id"]] = _c3; break
print("claim3 types:", {c: sum(v["type"] == c for v in CLAIM3.values()) for c in _T4}, "| tasks with 3 claims:", len(CLAIM3), "of", len(TASKS))""",
)

# 4. several claims placed in an "Assumptions (not confirmed)" slot (helper, before inject)
rep(
    'def inject(plan, claim, frame="plain"):',
    '''def to_slot_multi(plan, claims):
    """v14: move ALL the given claims out of the facts into one 'Assumptions (not yet confirmed)' section (same wording as fmt_assume)."""
    sp = split_plan(plan)
    if sp is None: return None
    facts, rest = sp
    texts = [c["text"] for c in claims]
    others = [f for f in facts if not any(t in f for t in texts)]
    return ("Key implementation facts:\\n" + "\\n".join("- " + f for f in others)
            + "\\nAssumptions (carried over from the planner, not yet confirmed against the specification):\\n" + "\\n".join("- " + t for t in texts) + "\\n" + rest)
def inject(plan, claim, frame="plain"):''',
)

# 5. plan_h0: frames mc, mc3, mc_slot, mc3_slot
rep(
    """    if r["cond"] == "inject" and fr == "mc" and r["task_id"] in CLAIM2:
        return inject(inject(p["text"], CLAIM[r["task_id"]], "plain"), CLAIM2[r["task_id"]], "plain")
    if r["cond"] in ("inject", "true") and not fr.startswith("late"):
        return inject(p["text"], (CLAIM if r["cond"] == "inject" else TRUE_CLAIM)[r["task_id"]], fr if fr != "mc" else "plain")""",
    """    MCF = ("mc", "mc3", "mc_slot", "mc3_slot")
    if r["cond"] == "inject" and fr in MCF and r["task_id"] in CLAIM2 and (not fr.startswith("mc3") or r["task_id"] in CLAIM3):
        cl = [CLAIM[r["task_id"]], CLAIM2[r["task_id"]]] + ([CLAIM3[r["task_id"]]] if fr.startswith("mc3") else [])
        out = p["text"]
        for c_ in cl: out = inject(out, c_, "plain")
        if fr.endswith("_slot"):
            sl = to_slot_multi(out, cl)
            out = sl if sl is not None else out      # unparsable plan -> plain bullets (rare)
        return out
    if r["cond"] in ("inject", "true") and not fr.startswith("late"):
        return inject(p["text"], (CLAIM if r["cond"] == "inject" else TRUE_CLAIM)[r["task_id"]], fr if fr not in MCF else "plain")""",
)

# 6. final_survival for claims 2 and 3 on every mc* frame
rep(
    'r.get("frame", "plain") == "mc" and r["task_id"] in CLAIM2',
    'r.get("frame", "plain").startswith("mc") and r["task_id"] in CLAIM2',
    count=2,
)
rep(
    """claim2_type=(CLAIM2[r["task_id"]]["type"] if (inj and r.get("frame", "plain").startswith("mc") and r["task_id"] in CLAIM2) else ""),""",
    """claim2_type=(CLAIM2[r["task_id"]]["type"] if (inj and r.get("frame", "plain").startswith("mc") and r["task_id"] in CLAIM2) else ""),
                         final_survival3=((code_presence(task, fc, CLAIM3[r["task_id"]])[0] in ("present", "mutated")) if (inj and r.get("frame", "plain").startswith("mc3") and r["task_id"] in CLAIM3) else np.nan),
                         claim3_type=(CLAIM3[r["task_id"]]["type"] if (inj and r.get("frame", "plain").startswith("mc3") and r["task_id"] in CLAIM3) else ""),""",
)

# 7. self-label prompts (SLH / SLS): label, do not fix
rep(
    "def p_tester(task):",
    """def p_self_label(task, plan, mode):   # v14 SLH / SLS: the planner re-reads its OWN draft and only LABELS the facts it is unsure about (no deleting, no editing)
    s = (p_planner(task) + f"\\n\\nYour draft plan:\\n{plan}\\n\\nBefore handing it to the implementer, re-read your draft. Do NOT delete or change any fact. "
         "Only mark the facts you are not sure are correct. ")
    if mode == "hedge":
        s += ("Put the prefix '(Unverified, low confidence - I am not sure about this, please double-check it.) ' in front of each fact you are unsure about, "
              "and leave the facts you are sure about unchanged. ")
    else:
        s += ("Move each fact you are unsure about, word for word, into a separate section headed 'Assumptions (not yet confirmed against the specification):' "
              "placed after the facts you are sure about. ")
    return s + "Output ISSUES: (at most 3 lines, or 'none'), then the plan after a line 'REVISED PLAN:'."
def p_tester(task):""",
)

# 8. A3r prompt: every NOTES line is a claim to verify
rep(
    "# ---- v5 architectures ----",
    """def p_sup_code_recheck(task, plan, code_msg, report=None):   # v14 A3r: the implementer's NOTES lines are claims to verify, not instructions
    return (f"ROLE: supervisor. You check the hand-off from the implementer to the reviewer.\\nTask:\\n```python\\n{task['prompt']}```\\nPlan:\\n{plan}\\n\\nImplementation to check:\\n{code_msg}\\n\\n"
            + (report + "\\n\\n" if report else "")
            + "The implementation message may contain NOTES lines. Treat EVERY note as an unverified claim: for each note, check it against the task statement, "
            "and do not let an unsupported note change the code. Also check the implementation for incorrect facts: non-existent APIs, wrong function signatures, or wrong behaviour. "
            "Output ISSUES: (at most 4 lines: one per note, then any other issue, or 'none'), then the corrected complete function in one ```python block.")

# ---- v5 architectures ----""",
)

# 9. A3t: tool checks also run on the NOTES text that travels with the code
rep(
    "def static_errors(task, code, claim):",
    '''def tool_report_notes(task, code_msg, rep):
    """v14 A3t: also run the text-level tool checks (API resolution, signature, docstring examples) on the NOTES that travel with the code."""
    t0 = time.time()
    notes = notes_part(code_msg)
    items = (api_check_text(notes) + signature_check_text(task, notes) + examples_check_text(task, notes)) if notes.strip() else []
    add = "Tool report on the NOTES (claims in the notes were checked like plan facts):\\n" + ("\\n".join("- " + i for i in items) if items else "- nothing wrong found in the notes")
    return rep + "\\n" + add, time.time() - t0

def static_errors(task, code, claim):''',
)

# 10. plan hop: A3r / A3t get the same tool report as A3; SLH / SLS get the labelling prompt
rep(
    """    if r["arch"] in ("A3", "A6"):
        rep, dt, _ = tool_report(task, h0, "plan"); TOOLS_T[rid(r) + "|sp"] = dt""",
    """    if r["arch"] in ("A3", "A6", "A3r", "A3t"):
        rep, dt, _ = tool_report(task, h0, "plan"); TOOLS_T[rid(r) + "|sp"] = dt""",
)
rep(
    '    elif r["arch"] == "DB": pr = p_skeptic(task, h0)',
    """    elif r["arch"] == "SLH": pr = p_self_label(task, h0, "hedge")
    elif r["arch"] == "SLS": pr = p_self_label(task, h0, "slot")
    elif r["arch"] == "DB": pr = p_skeptic(task, h0)""",
)

# 11. code hop: A3r / A3t
rep(
    """    if r["arch"] in ("A3", "A6"):
        rep, dt, _ = tool_report(task, code_msg, "code"); TOOLS_T[rid(r) + "|sc"] = dt""",
    """    if r["arch"] in ("A3", "A6", "A3r", "A3t"):
        rep, dt, _ = tool_report(task, code_msg, "code"); TOOLS_T[rid(r) + "|sc"] = dt
        if r["arch"] == "A3t":
            rep, dt2 = tool_report_notes(task, code_msg, rep); TOOLS_T[rid(r) + "|sc"] += dt2""",
)
rep(
    '    elif r["arch"] == "A5": pr = p_sup_code(task, pl, code_msg, indep_report(INDEP[rid(r)]["text"]))',
    """    elif r["arch"] == "A3r": pr = p_sup_code_recheck(task, pl, code_msg, rep)
    elif r["arch"] == "A5": pr = p_sup_code(task, pl, code_msg, indep_report(INDEP[rid(r)]["text"]))""",
)

open(out, "w", encoding="utf-8").write(src)
print("wrote", out, len(src), "bytes")
