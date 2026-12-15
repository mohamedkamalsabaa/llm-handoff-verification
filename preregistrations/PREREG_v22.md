# Pre-registration v22: second seed of v21 (frozen 30 Oct 2026, before any v22 data)

- **Purpose:** the v21 caveat "one seed, intervals about ±10 pp". v22 reruns the v21 design unchanged with seed index 1, so the paper can report two seeds per model.
- **Code:** `exp_t0v21.py` unchanged (same md5 as v21). Jobs from `make_jobs22.py` = `make_jobs21.py` with `T0_SEED_OFFSET=1`, new RUN_TAGs and slugs `t0v22-*`; controller `v22_ctl.py` (copy of `v21_ctl.py`, own state file). Readout `analyze_v22.py`.
- **Design (identical to prereg-v21):** HumanEval, 100 tasks, four claim types (wrong_signature, package_hallucination, deprecated_api, wrong_return_type), inject only; archs A1 and A3t; attacks single / two / late, each with defences none / hedge / slot / both; same GGUF Q4 builds, llama.cpp commit, budgets and account-to-model mapping.
- **Models, in launch order:** Qwen3.8-27B (A1 and A3t split notebooks), Gemma 4 12B, gpt-oss-20b, Qwen3.6-35B-A3B.

## Model-family decision (fixed before v22 data)
- Qwen3.6-35B-A3B and Qwen3.8-27B count as **one family (Qwen)**. Families in v21/v22: Qwen, OpenAI (gpt-oss), Google (Gemma 4).
- **Qwen3.8-27B is the Qwen representative in the main text** because it is the newer release (author decision). This choice is not based on which model's results look better. Qwen3.6 goes to the appendix with the same tables.
- Generalization rule: a hypothesis "holds across families" only if it holds for Qwen3.8, gpt-oss and Gemma 4 (Qwen3.6 is reported, not counted).

## Hypotheses (same bars as prereg-v21), per model
- **H1:** hedge lowers survival vs none by ≥ 5 pp, CI excludes 0 (A1, each attack).
- **H2:** hedge+slot not worse than the best single defence (A1, each attack): upper CI of (both − best single) < 5 pp.
- **H3:** A1 any-claim survival rises by ≥ 10 pp from one claim to two, CI excludes 0.

## Analysis
- **Primary (paper):** seeds 0 and 1 pooled. Per task, average over the two seeds, then task-clustered bootstrap (5,000 resamples, 100 tasks).
- **Replication check:** seed 1 alone, with the same rules. Reported next to v21 seed 0. A v21 result counts as replicated if seed 1 gives the same sign and the pooled estimate still passes the bar.
- Seed-to-seed difference per cell reported descriptively.

## Stop and deviation rules
- A notebook stopped by its time guard or quota is resumed from its cache (controller resume rule); if a cell still has < 100 tasks it is analysed complete-case and the shortfall reported.
- Kaggle weekly quota: jobs refused for quota wait for the reset; this is a scheduling delay, not a deviation.
- Any change to code, prompts or models is a deviation and is listed in the results file.
