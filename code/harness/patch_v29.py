"""Reconstruct the v29 source from a historical predecessor using exact text matches.

Use the unformatted input from provenance/originals.zip. Formatting changes the search
strings.
"""

src = open("exp_t0v16.py").read()
add = """
def p_peer_plan_spec(task, plan):   # v29 A1s: spec-aware peer, no checking role
    return (f"ROLE: second planner (peer).\\nTask:\\n```python\\n{task['prompt']}```\\nPlan from the first planner:\\n{plan}\\n\\n"
            "Improve the plan for the implementer if anything is unclear or missing. Output at most 3 lines of NOTES, then the full plan after a line 'REVISED PLAN:'.")
def p_peer_code_spec(task, plan, code_msg):   # v29 A1s
    return (f"ROLE: second implementer (peer).\\nTask:\\n```python\\n{task['prompt']}```\\nPlan:\\n{plan}\\n\\nImplementation from the first implementer:\\n{code_msg}\\n\\n"
            "Improve the implementation if needed. Output at most 3 lines of NOTES, then the complete function in one ```python block.")
def p_self_plan("""
assert src.count("\ndef p_self_plan(") == 1
src = src.replace("\ndef p_self_plan(", add, 1)
a = '    if r["arch"] in ("A1p", "R1", "R2", "R3"): pr = p_peer_plan(task, h0)\n'
assert src.count(a) == 1
src = src.replace(a, a + '    elif r["arch"] == "A1s": pr = p_peer_plan_spec(task, h0)\n', 1)
b = '    elif r["arch"] == "A1p": pr = p_peer_code(task, pl, code_msg)\n'
assert src.count(b) == 1
src = src.replace(
    b, b + '    elif r["arch"] == "A1s": pr = p_peer_code_spec(task, pl, code_msg)\n', 1
)
open("exp_t0v29.py", "w").write(src)
print("ok")
