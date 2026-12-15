# PREREG v8 - confirmation of the two v7 leads (frozen 2026-10-12, before any v8 data)

Script: exp_t0v7.py unchanged (md5 f9e0481c...). Same task sample seed (2026), shared plans per (task, seed), paired contrasts.
Design: 3 model families (Qwen2.5-7B-Instruct, Qwen2.5-Coder-14B-AWQ, Llama-3.1-8B), HumanEval + MBPP, 150 tasks each.
Estimation: task-clustered bootstrap 95% CI (clusters = model x dataset x task), GEE robustness. Bar |delta| >= 5 pp (as v5/v6).
Shortlist rule (as v6): CONFIRMED = pooled delta passes AND passes in >= 2 of 3 families (family = same model across both datasets).

## C1 - independent execution check (A6)
Archs A1, A3, A4, A6. Claims: wrong_return_type (2/3 of tasks, primary), deprecated_api (1/3, control). 3 seeds.
Primary: P-C1 = A3 - A6 final survival on wrong_return_type (A6 lower = better). Secondary: A4 - A6; control A3 - A6 on deprecated_api (expect ~0).
Guards: G1 clean pass A6 - A3 >= -5 pp pooled; cost (tokens, calls) A6 vs A3.
Known limit stated up front: Qwen-7B has A3 survival ~7% on wrong_return_type (floor), so it cannot show an effect; the >=2/3-family rule is therefore evaluated with Coder-14B and Llama-8B both required plus pooled.

## C2 - hedged framing
Archs A1, A2, A3. Claims: wrong_signature, package_hallucination, deprecated_api, wrong_return_type (round-robin). Frames plain, hedged (v7 wording). 2 seeds; clean runs once.
Primary: P-C2 = A1 plain - hedged final survival (confirms the v7 exploratory lead). Secondary: A2 plain - hedged, A3 plain - hedged (does hedging make checkers flag more), flag rate by framing.
Authority framing is not re-run (v7: no effect).

## Disclosed
Leads came from screens (single dataset, 100 tasks); winner's-curse is possible, so confirmation effects may be smaller. HF token absent => Llama via the ungated mirror. Tester shares the agents' model.
