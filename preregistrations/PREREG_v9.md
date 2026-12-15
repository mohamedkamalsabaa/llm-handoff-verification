# PREREG v9 - screens 3 (relay depth) and 4 (hand-off format) (frozen 2026-10-12, before any v9 data)

Purpose: SCREENS (leads, not paper results; detect only >= 8 pp effects). Script exp_t0v8.py = frozen exp_t0v7.py + patch_v8.py (exact-once replacements). HumanEval, 100 tasks, 2 seeds, plans shared per (task, seed), claim types wrong_signature, package_hallucination, deprecated_api, wrong_return_type (round-robin), spec hidden from workers (planner-v3 as v7). Models Qwen2.5-7B, Qwen2.5-Coder-14B-AWQ, Llama-3.1-8B (3 jobs; each job runs screen 3 then screen 4). Pass = |Delta| >= 8 pp AND task-clustered bootstrap 95% CI excludes 0 (stats.verdict bar=8).

## Screen 3 - relay depth (gap 3)
Question: does the chain length by itself change whether a false hand-off claim survives (washing out vs laundering through repeated re-statement)?
Archs: A1 (depth 0), R1, R2, R3 = 1, 2, 3 extra PEER relay agents rewriting the plan (no spec, no checking role, same prompt as A1p) before the implementer; no code-hop check. Frame plain.
Primary P4 (per model): R3 - A1 final survival (two-sided; sign reported). Secondary: R1-A1, R2-R1, R3-R2; linear trend of survival on depth (GEE).
GO: P4 passes in >= 2 of 3 models with the SAME sign. NO-GO: |P4| < 5 pp in all models. MIXED otherwise.
Interpretation guard: R_k also adds compute (k extra calls); a depth effect is a depth-plus-compute effect (A1p-style compute control is R1).

## Screen 4 - hand-off format (gap 4)
Question: does the structure of the hand-off message change adoption of a false claim, holding content fixed?
Formats (same claim text, same other facts, same steps; only structure changes; frozen in patch_v8.py): plain (bullets; baseline), fmt_xml (<handoff><facts><fact>..), fmt_prose (facts merged into one paragraph, claim second), fmt_assume (claim moved into an 'Assumptions (carried over from the planner, not yet confirmed against the specification)' list), fmt_table (| fact | source=planner | table).
Archs A1 (no check) and A2 (LLM supervisor); clean runs once.
Primary P5 (per model, A1): plain - fmt_assume (does an explicit assumptions slot, the structural analogue of hedging, reduce adoption?). Secondary: plain - each other format on A1 and A2; flag rate by format; fmt_fallback (unparsable plans, expected 0).
GO: P5 passes in >= 2 of 3 models. Any other format counts as an exploratory lead only (4 contrasts per model; multiplicity disclosed, no correction).
MIXED/NO-GO as in screen 3.

## Disclosed limits
Screens: one dataset, 100 tasks; peer relay prompt is one fixed phrasing; formats are four fixed templates; fmt_prose moves the claim from first to second position; Llama via ungated mirror; results are leads until confirmed with the full design.
