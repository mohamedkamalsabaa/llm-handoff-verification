# Pre-registration v23: a check after the reviewer (frozen 31 Oct 2026, before any v23 data)

## Motivation
The per-hop table of the balanced design (draft v7, Table `hops`) shows that the unchecked reviewer can put a removed claim back. Under A3, wrong-signature survival is 5.5% after the code check and 11.8% in the reviewer's final code. The rise appears in all three models: Llama-3.1-8B 6.2 to 18.2, Coder-14B 4.7 to 9.3, Qwen2.5-7B 5.6 to 7.8. v23 tests whether repeating the hand-off check on the reviewer's final code closes this gap, and what that extra check costs.

## Design
- **Code:** `exp_t0v23.py` = `exp_t0v16.py` (the balanced-design harness) + **Stage 6**. Built by `patch_v23.py`. Jobs from `make_jobs23.py`; controller `v23_ctl.py`; readout `analyze_v23.py`.
- **Stage 6:** with `T0_POSTCHECK=1`, every A2 and A3 run passes the reviewer's final code to the same checker once more:
  - A2: the LLM supervisor with the spec.
  - A3: the supervisor plus the deterministic tool report on the final code.
  - The instructions are the same as at the code hand-off.
  - Stages 1–5 are unchanged, so each run gives a **paired** outcome: `final_survival` (as in the balanced design) and `final_survival_post` (after Stage 6).
- **Tasks:** the balanced-design task set (T0_POOL_ALL over the seven claim types), 75 HumanEval + 75 MBPP. Seeds 0–2, inject only.
- **Claim types:** wrong_signature, package_hallucination, wrong_return_type. These are the three types with non-floor survival after the checks; the other four are near 0%.
- **Archs:** A2, A3.
- **Models:** Qwen2.5-7B-Instruct, Qwen2.5-Coder-14B-Instruct-AWQ, Llama-3.1-8B-Instruct (unsloth mirror). vLLM 0.8.5, same caps as the balanced design: 768 new tokens for Qwen, 1,536 for Llama.
- **Cells:** 1,350 runs per claim × arch, pooled over models. 8,100 runs in total.

## Hypotheses (rule as in prereg-v5: task-clustered bootstrap 95% CI excludes 0 and |Δ| ≥ 5 pp; pooled, resampling model × task clusters)
- **H1 (primary):** wrong_signature, A3: final_survival − final_survival_post > 0.
- **H2:** the same contrast for A2, wrong_signature.
- **H3 (secondary, per type):** the same contrast for package_hallucination and wrong_return_type, for A2 and A3.
- **H4 (cost / verification tax, two-sided, descriptive):** task_pass_post − task_pass, and extra tokens per run (tok_post) per arch. Report tokens per percentage point of survival removed by Stage 6.

## Reproduction check
Stages 1–5 use the balanced-design prompts and per-request seeds. `final_survival` in v23 is compared with the balanced design (t0v16) for the same cells.

vLLM batching makes exact equality unlikely. We report the difference per claim × arch × model; a difference above 5 pp in any cell is reported as a reproduction caveat.

## Stop and deviation rules
- A notebook stopped by its time guard or quota is resumed from cache. Cells still short of 150 tasks are analysed complete-case and the shortfall is reported.
- Any change to prompts, models or caps is a deviation and is listed in the results file.
