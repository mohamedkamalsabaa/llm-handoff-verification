# Pre-registration v19: second seeds, true-fact cost, Qwen3-8B replication, defences on BigCodeBench-Hard

Date written: 2026-10-25 (before any v19 result). Follows `v15-factorial-results-2026-10-23.md`, `v18-bigcodebench-hard-results-2026-10-23.md`.
Code: `pilots/v6/exp_t0v15.py` (md5 019bf23f, the code of the first factorial; HumanEval jobs) and `pilots/v6/exp_t0v19.py` (md5 c2f17f92 = exp_t0v18 + the v15 frames via `patch_v15.py`; BigCodeBench jobs). Builder: `make_jobs19.py`. Stub-tested on BCB with frames, seed offset and the `true` condition; the HumanEval jobs reuse code that already produced the v15 results.
Status: written before any v19 notebook finished.

## Jobs (10 notebooks, 4 allowed accounts, 2 at a time per account)
| slug | model | content |
|---|---|---|
| s2f1-{q7,c14,l8} | Qwen-7B, Coder-14B, Llama-8B | factorial part 1 (single + two-claim frames x A1/A3t/SLR), HumanEval, 100 tasks, seed index 1 (`T0_SEED_OFFSET=1`) |
| s2f2-{q7,c14,l8} | same | late frames x A1/A3t/SLR, seed index 1; plus `cost_*`: true-fact cost of plain / hedged_suffix / fmt_assume / fmt_assume_hs, A1 + A3t, 150 tasks x 2 seeds, condition `true` |
| q3-f1, q3-f2 | Qwen3-8B (thinking off) | same frames (A1, A3t), 100 tasks x 2 seeds; plus true-fact cost |
| bcb-{c14,q3}-def | Coder-14B, Qwen3-8B | BigCodeBench-Hard (79 frozen tasks, worker sees docstring as in v18), claims package_hallucination / wrong_signature / deprecated_api, A1 + A3, frames plain / hedged_suffix / fmt_assume / fmt_assume_hs, 2 seeds |

## Hypotheses and bars (same rules as v14/v15)
- H1 (second seed, 3 families): seed-0 and seed-1 pooled, task-clustered bootstrap (10,000), 95% CI. (a) hedge+slot beats the best single defence by >= 5 pp under A1 in single, two-claim and late attacks in >= 2 of 3 families (merge rule of v15 unchanged); (b) one defence cuts survival >= 5 pp under the late or two-claim attack in >= 2 of 3 families. Under A3t results are reported separately (survival already low). Seed-1 direction agreeing with seed 0 is reported per cell.
- H2 (cost on true facts): task pass with a true claim wrapped in the frame is within 4 pp of plain, for hedged_suffix, fmt_assume and fmt_assume_hs, under A1 and A3t; per family, CI reported. A failure is a reportable cost, not a reason to drop a result.
- H3 (Qwen3-8B replication, does not count toward the 2-of-3 rule): hedged_suffix lowers A1 survival >= 5 pp under single, two-claim and late attacks; any-claim survival rises from one claim to two by >= 10 pp under A1; slot reported as model-dependent.
- H4 (BigCodeBench-Hard, descriptive with a 5 pp reference): hedged_suffix and fmt_assume_hs lower A1 survival of package_hallucination, wrong_signature and deprecated_api versus plain on Qwen3-8B and Coder-14B. Note the worker-visibility setting differs from the HumanEval/MBPP design.
- Offline (no GPU), planned: claim-count check. Compare observed any-claim survival under two claims with the independence expectation 1-(1-p1)(1-p2), where p1, p2 are per-claim survivals of the same claim types on the same tasks (from the single-claim cells), to show the rise is more than probability arithmetic.

## Not run in v19
- SWE-bench Lite pilot: needs per-repository execution environments and long contexts, not feasible on Kaggle notebooks; BigCodeBench-Hard with defences replaces it as the realistic-benchmark check.
- Frontier (Gemini) lead: free tier returned HTTP 429; needs paid quota or another provider.
- Literature novelty check and the 60-row human detector labels: not compute tasks.

## Deviations log
- (empty at writing)
