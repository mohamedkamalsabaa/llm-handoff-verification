# Pre-registration v26: environment-drift bridge (frozen 27 Nov 2026, before any v26 data)

## Purpose
The Kaggle image changed after 31 Oct 2026 (Python 3.13 / CUDA 13; deviation D1 of prereg-v24). All first-150-task runs (balanced design, t0v16) were made on the old image; the v24 new-task runs were made on the new image. The old-minus-new selection check therefore mixes two things: different tasks and a different environment. This bridge separates them: the **same** tasks, claims, models, prompts and seeds, re-run on the new image, are compared with the stored old-image runs.

## Design
- **Code:** exp_t0v24a.py (md5 dffe6762, the v16 harness with the D3 patch); the harness is otherwise unchanged. vLLM pinned as in v16.
- **Tasks:** the first 40 HumanEval and the first 40 MBPP tasks of the balanced pool (T0_SKIP=0, T0_NTASKS=40, same pool and order as t0v16). 80 tasks per model.
- **Claim types:** deprecated_api, wrong_signature, package_hallucination, wrong_return_type (the four types with non-floor survival in A1).
- **Archs:** A1, A3. **Seeds:** 0-2, same per-request seeds as t0v16. Inject only.
- **Models:** Qwen2.5-7B-Instruct, Qwen2.5-Coder-14B-Instruct-AWQ, Llama-3.1-8B-Instruct; same token caps as v24 (Llama 1,536).
- **Cells:** 80 tasks x 3 seeds x 2 archs x 4 claims = 1,920 runs per model, 5,760 in total. One notebook per model (t0v26-q7 acct3, t0v26-c14 acct1, t0v26-l8 acct2; builder make_jobs26.py).
- **Reference:** the stored t0v16 rows for the same (model, task, claim, arch, seed).

## Hypotheses and bars
- **H0 (no environment effect, primary):** for each arch (A1, A3), the paired difference new-image minus old-image in final survival, pooled over models and the four claim types, has a task-clustered bootstrap 95% CI (2000 resamples, seed 0) inside +/-5 pp (equivalence in the sense of the practical bar). Reported: the point estimate and CI per arch, per claim type, per model.
- **H1 (contrast stability, secondary):** the A1-A3 contrast of final survival on the new image minus the same contrast on the old image has a CI inside +/-5 pp.
- **Interpretation rule.** If H0 and H1 hold: the environment change does not account for any old-minus-new difference in the replication, and the selection check measures task selection only. If an arch or claim type falls outside +/-5 pp, that cell is reported as an environment effect, and the pooled old/new numbers for that cell carry a caveat.
- **Noise caveat.** vLLM batching is not bit-reproducible, so some old-new difference is expected even in an identical environment; no old-old rerun exists (the old image is gone), so the bridge cannot separate batching noise from environment shift. Reported as such.

## Deviation rules
Any change to code, prompts, caps or models is listed in the results file. A notebook stopped by the time guard or quota is resumed on the same account; cells short of 80 tasks are analysed complete-case and the shortfall is reported.

## Results (FINAL, 27 Nov 2026 15:10 UTC). analyze_v26.py, results/v26_analysis.txt
All three notebooks COMPLETE: 5,760 new runs; 240 model x task units; 1,920 paired cells (3 old and 3 new seeds per cell). No deviations.
- **H0 holds.** New - old final survival: A1 -0.2 pp [-0.6, +0.1]; A3 -0.0 [-0.4, +0.4].
- Per claim type (A1 / A3): deprecated_api -0.1 / -0.1; wrong_signature -0.4 / -0.4; package_hallucination -0.3 / +0.0; wrong_return_type -0.1 / +0.6. All CIs inside +/-2 pp.
- Per model (A1 / A3): Qwen-7B -0.4 / -0.0; Coder-14B -0.1 / -0.1; Llama-8B -0.2 / +0.1. All equivalent.
- **H1 holds.** A1-A3 contrast new - old -0.2 [-0.8, +0.3]; per claim between -0.7 and +0.0, all CIs inside +/-2 pp.
- **Conclusion for the paper:** re-running identical tasks, prompts and seeds on the post-31-Oct image reproduces the old final survival to within 1 pp in every model, claim type and architecture. The environment change (D1) therefore does not explain any old-minus-new difference in the v24 replication; those differences reflect task selection. (Remaining caveat: batching noise and environment shift cannot be separated, but their sum is below 1 pp.)
