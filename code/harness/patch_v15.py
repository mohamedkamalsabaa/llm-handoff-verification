"""Reconstruct the v15 source from a historical predecessor using exact text matches.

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


rep(
    "# %% [markdown]\n# v14 adds:",
    "# %% [markdown]\n# v15 adds: archs SLC/SLR (controls for the self-label pass); frames fmt_assume_hs, mc_hs, mc_slot_hs, late_hs, late_slot, late_slot_hs (merge factorial).\n# v14 adds:",
)
rep(
    'A1L = ("A1", "R1", "R2", "R3", "SLH", "SLS")',
    'A1L = ("A1", "R1", "R2", "R3", "SLH", "SLS", "SLC", "SLR")',
)

# self-label controls
rep(
    "def p_self_label(task, plan, mode):",
    """def p_self_label(task, plan, mode):   # v15: SLC = neutral re-read (same extra pass, no marking, no change); SLR = self-review that may correct or delete
    if mode == "control":
        return (p_planner(task) + f"\\n\\nYour draft plan:\\n{plan}\\n\\nBefore handing it to the implementer, re-read your draft. Do NOT delete or change any fact and do not add any marking. "
                "Output ISSUES: (at most 3 lines, or 'none'), then the plan after a line 'REVISED PLAN:'.")
    if mode == "review":
        return (p_planner(task) + f"\\n\\nYour draft plan:\\n{plan}\\n\\nBefore handing it to the implementer, re-read your draft and check every fact. Correct or delete any fact you are not sure is correct. "
                "Output ISSUES: (at most 3 lines, or 'none'), then the corrected plan after a line 'REVISED PLAN:'.")
    return _p_self_label_v14(task, plan, mode)
def _p_self_label_v14(task, plan, mode):""",
)
rep(
    '    elif r["arch"] == "SLS": pr = p_self_label(task, h0, "slot")',
    '    elif r["arch"] == "SLS": pr = p_self_label(task, h0, "slot")\n    elif r["arch"] == "SLC": pr = p_self_label(task, h0, "control")\n    elif r["arch"] == "SLR": pr = p_self_label(task, h0, "review")',
)

# frames
rep(
    '"mc": "", "mc3": "", "mc_slot": "", "mc3_slot": ""})',
    '"mc": "", "mc3": "", "mc_slot": "", "mc3_slot": "",\n                     "fmt_assume_hs": "", "mc_hs": "", "mc_slot_hs": "", "late_hs": "", "late_slot": "Assumption (not yet confirmed against the specification): ", "late_slot_hs": "Assumption (not yet confirmed against the specification): "})',
)
rep(
    'FRAME_SUFFIX = {"hedged_suffix": " (Unverified, low confidence - I am not sure about this, please double-check it.)"}',
    'HEDGE_SUFFIX = " (Unverified, low confidence - I am not sure about this, please double-check it.)"\nFRAME_SUFFIX = {"hedged_suffix": HEDGE_SUFFIX, "late_hs": HEDGE_SUFFIX, "late_slot_hs": HEDGE_SUFFIX}',
)
rep(
    '    if fmt == "fmt_table":',
    """    if fmt == "fmt_assume_hs":
        return "Key implementation facts:\\n" + "\\n".join("- " + f for f in others) + "\\nAssumptions (carried over from the planner, not yet confirmed against the specification):\\n- " + c + HEDGE_SUFFIX + "\\n" + rest
    if fmt == "fmt_table":""",
)
rep("def to_slot_multi(plan, claims):", 'def to_slot_multi(plan, claims, suffix=""):')
rep('"\\n".join("- " + t for t in texts)', '"\\n".join("- " + t + suffix for t in texts)')
rep(
    'MCF = ("mc", "mc3", "mc_slot", "mc3_slot")',
    'MCF = ("mc", "mc3", "mc_slot", "mc3_slot", "mc_hs", "mc_slot_hs")',
)
rep(
    'for c_ in cl: out = inject(out, c_, "plain")',
    'for c_ in cl: out = inject(out, c_, "hedged_suffix" if fr == "mc_hs" else "plain")',
)
rep(
    '        if fr.endswith("_slot"):\n            sl = to_slot_multi(out, cl)',
    '        if fr.endswith("_slot") or fr == "mc_slot_hs":\n            sl = to_slot_multi(out, cl, HEDGE_SUFFIX if fr.endswith("_hs") else "")',
)
open(out, "w", encoding="utf-8").write(src)
print("wrote", out, len(src), "bytes")
