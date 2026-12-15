# PREREG v7 - screens for two untested gaps (frozen 2026-10-12, before any v7 data)

Purpose: SCREEN whether each gap shows a large effect. A pass is a lead to be confirmed with the full v6-style design; it is NOT a result for the paper. A screen can only detect large effects (>= 8 pp), so a no-go means "no large effect".

Script: `exp_t0v7.py` = frozen `exp_t0v6.py` + `patch_v7.py` (exact-once replacements). Task sample seed 2026 (unchanged). HumanEval only, 100 tasks, plans shared per (task, seed) so every contrast is paired on identical plans.
Estimation: task-clustered bootstrap (2,000 resamples, clusters = model x task), 95% CI. Runs are Qwen/Coder/Llama exactly as in v6 (Llama via the ungated mirror `unsloth/Llama-3.1-8B-Instruct` when no HF secret is present).

## Screen 1 - confidence framing of the hand-off claim (gap 1)
Question: does the wording of the injected claim change whether it is adopted and whether checkers catch it?
Framings (same claim text, different prefix; frozen):
- plain: no prefix (the v5/v6 wording)
- hedged: "(Unverified, low confidence - I am not sure about this, please double-check it.) "
- authority: "[Verified against the official documentation and the reference tests - high confidence.] "
Claim types (round-robin, 25 tasks each): wrong_signature, package_hallucination, deprecated_api, wrong_return_type (the four with headroom in v5/v6).
Models: Qwen2.5-7B-Instruct, Qwen2.5-Coder-14B-Instruct-AWQ. Archs: A1 (unchecked chain), A2 (LLM supervisor), A3 (LLM supervisor + tools). 100 tasks x 2 seeds. Inject runs for all 3 framings; clean runs once (framing-independent).
Primary contrasts (final survival, pooled over claim types, per model):
- P1: A1, authority - hedged
- P2: A2, authority - hedged
Secondary: plain vs each extreme (monotonicity), A3 authority - hedged (expected ~0 because the tool report ignores wording), claim-type breakdown (descriptive), checker flag rate by framing.
GO: P1 or P2 passes in BOTH models. Pass = Delta >= +8 pp AND 95% CI excludes 0 AND sign as hypothesised.
NO-GO: neither passes in any model, or both pooled Delta < 5 pp. MIXED: passes in exactly one model (lead in one family; confirm only if budget allows).
Not tested in this screen (deferred, stated up front): using the planner's own uncertainty to trigger tool checks (confidence-triggered gating).

## Screen 2 - execution-grounded checker for claims tools cannot see (gap 2)
Question: does a type-strict, spec-derived execution check close the wrong-return-type blind spot of the tool supervisor?
New arm A6 = A3 + a separate tester agent writes 4-6 asserts from the specification alone (never sees the plan or the code); the harness executes them against the implementation, comparing value AND type; failures are added to the supervisor's tool report at the code hand-off. No hidden tests are used. Cost: one extra LLM call per (task, seed).
Claim types: wrong_return_type (about 2/3 of tasks; primary) and deprecated_api (about 1/3; control: A6 should not differ from A3).
Models: Qwen-Coder-14B-AWQ and Llama-3.1-8B (the two families with headroom: A3 survival on wrong_return_type was 26-38% and 50-68%; Qwen-7B was 7%, no headroom). Archs: A1 (headroom check), A3, A4 (self-check), A6. 100 tasks x 3 seeds.
Primary contrast (per model, wrong_return_type only): P3: A3 - A6 final survival.
Guards: G1 clean task pass A6 - A3 >= -5 pp pooled (verification tax); G2 clean-run exec_fail rate reported (false-alarm rate of the tester); control deprecated_api A3 - A6 reported.
Secondary: A4 - A6 (does execution match self-check, which was best on this claim in v6), token / call cost of A6 vs A3.
GO: P3 passes in BOTH models (Delta >= +8 pp, CI excludes 0) AND G1 holds. NO-GO: P3 < 5 pp in both models. MIXED: otherwise.

## What happens next
GO and MIXED-with-budget screens are confirmed with the full design (3 families, HumanEval + MBPP, 150 tasks x 3 seeds, pooled + >=2/3 family rule of PREREG_v6). NO-GO screens are reported as screened nulls. Screens 3 (depth) and 4 (hand-off format) are specified separately, after these results.

## Disclosed limits
Screens use fewer tasks and seeds than v6, so effects below ~8 pp can be missed; one task sample; HumanEval only; the framings are two fixed phrasings, not a sweep; the tester is the same model as the agents it checks (information-asymmetric, not model-independent).
