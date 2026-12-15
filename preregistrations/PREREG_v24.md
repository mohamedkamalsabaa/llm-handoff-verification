# Pre-registration v24: new tasks to enlarge the samples (frozen 17 Nov 2026, before any v24 data)

## Purpose
Answer "the samples are small" for the two main result tables. The first 75 HumanEval and 75 MBPP tasks (balanced design, v16/v23) and the first 100 HumanEval tasks (four GGUF families, v21/v22) are already run. v24 runs only the tasks that come after them in the same fixed task stream. No hypothesis, prompt, model, cap or bar changes.

## Task selection (checked offline, test_v24.py)
- Same selector as before plus `T0_SKIP`. The claim index counts skipped tasks, so every new task gets the claim it would have had in one long run. SKIP=0 reproduces the old tasks exactly; SKIP=s equals the tail of one long run (all checks pass).
- Eligible pools (tasks on which all 7 claim types can be built, v16 rule): HumanEval 152, MBPP 374. New tasks for block A and F: HumanEval 77 (after 75), MBPP 299 (after 75). Total pool 526, not 591.
- Four-GGUF pool (v21 rule, 4 claim types, no pool rule): HumanEval 153 (53 left after the first 100), MBPP 385. New tasks: HumanEval 53 + MBPP first 47 = 100 per model. First use of MBPP with the GGUF harness; checked by a smoke test.

## Blocks (code = old code + T0_SKIP only)
| Block | Code (md5) | Design | New runs |
|---|---|---|---|
| A (Tier 1: wrong_signature, package_hallucination, wrong_return_type, deprecated_api; Tier 2: fake_api, fake_kwarg, false_behavior) | exp_t0v24a.py (067abcff; dffe6762 from D3) from exp_t0v16 | Qwen2.5-7B, Qwen2.5-Coder-14B-AWQ, Llama-3.1-8B; 3 seeds; inject; A1-A4; caps as v16 | 376 tasks x 7 claims x 3 seeds x 4 archs x 3 models = 94,752 |
| F (Tier 2) | exp_t0v24f.py (1936dc51; 9b6641a3 from D4) from exp_t0v23 | v23 post-check: wrong_signature, package_hallucination, wrong_return_type; A2, A3; 3 seeds | 376 x 3 x 3 x 2 x 3 = 20,304 |
| B (Tier 1) | exp_t0v24g.py (1928edb1) from exp_t0v21 | v21/v22 design: Qwen3.8-27B, gpt-oss-20b, Gemma 4 12B, Qwen3.6-35B-A3B (appendix); attacks single/two/late; defences none/hedge/slot/both; A1 and A3t; seeds 0 and 1 | 100 new tasks x 2 seeds per model |
| C (Tier 3, added 18 Nov 2026, see Addendum C) | exp_t0v24c.py (bcc2c2ad) from exp_t0v7 (f9e0481c, the file prereg-v8 froze) | v8 designs on MBPP only: C1 (A1, A3, A4, A6; wrong_return_type x2 : deprecated_api x1; 3 seeds; plain; clean control) and C2 (A1, A2, A3; four claim types; plain vs hedged; 2 seeds); Qwen2.5-7B, Coder-14B-AWQ, Llama-3.1-8B | C1: 234 new tasks; C2: 235 new tasks; per model |

## Hypotheses and bars (unchanged)
- Block A and F: the contrasts and bars of prereg-v5/v6/v8/v23 (task-clustered bootstrap 95% CI excludes 0 and |delta| >= 5 pp; 2-of-3 model families for confirmation).
- Block B: H1, H2, H3 of prereg-v21/v22 with the same bars; the family rule of prereg-v22 (Qwen3.8, gpt-oss, Gemma 4 count; Qwen3.6 is appendix).
- Block C: prereg-v8 unchanged (see Addendum C).

## Analysis
1. **Primary (paper):** old and new tasks pooled, per cell, task-clustered bootstrap. The table reports tasks per cell, seeds, runs, and MDE.
2. **Replication:** new tasks alone, same contrasts and bars. A result counts as replicated if the sign matches and the bar is still met.
3. **Selection check:** for every primary contrast, old-task estimate minus new-task estimate with a task-clustered CI. A difference above 5 pp with CI excluding 0 is reported as a task-selection effect.
4. Seed agreement and ICC/design effect recomputed on the pooled data.
5. Tier order: Tier 1 (A non-floor claims, B) is launched first; Tier 2 (A floor claims, F) next; Tier 3 (C) last. Tier 2 and 3 are reported even if they finish later.

## Stop and deviation rules
- A notebook stopped by its time guard or by quota is resumed from its cache on another account (controller resume rule). A cell still short of its tasks is analysed complete-case and the shortfall reported.
- Clean-pass rule of v6 does not apply to blocks A, F, B (inject only). Any change to code, prompts, models or caps is a deviation, listed in the results file with date and reason.
- Quota refusals wait for the weekly reset (Saturday 00:00 UTC); this is scheduling, not a deviation.
- Accounts: acct1, acct2, acct3, acct4, and acct5, added on 17 Nov 2026; acct6 and acct7 added on 19 Nov 2026 (scheduling only). No other account is used.

## Addendum C (frozen 18 Nov 2026, before any block C data): A6 and hedged framing on new MBPP tasks
**Why.** The two headline vLLM results of v8 (C1: independent type-strict execution check A6, pooled +16.7 pp; C2: hedged framing, pooled +10.6 pp) came from the first 150 tasks of each dataset and were not in the v16 design (A1-A4 only, no hedging), so blocks A and F do not enlarge them.
**What v8 already covers.** v8 used a shuffled stream (seed 2026) and took the first 150 eligible tasks. HumanEval has only 153 eligible tasks for these claim types, so v8 already used 150 of 153: HumanEval is NOT extended (3 tasks left, not worth a run). MBPP has 384 (C1 claim mix) and 385 (C2 claim mix) eligible tasks, so 234 and 235 new tasks remain.
**Design.** Same notebook environment as the v8 notebooks (model, T0_SPEC_VIS=none, archs, claim mix, seeds, frames, NBOOT=500, TIME_BUDGET_H=8.0); only T0_SKIP=150 and T0_NTASKS=234 (C1) / 235 (C2) are added. Llama-3.1-8B via the same ungated mirror as v8. Code: exp_t0v7.py with T0_SKIP (the selector) and `default=str` in the log write (as D3); everything else byte-identical.
**Checks done offline (test_v24c.py, all pass):** SKIP=0 reproduces the v8 task and claim lists exactly for both claim mixes and both datasets; SKIP=150 equals the tail of one long run.
**Hypotheses and bars:** prereg-v8 unchanged. P-C1 = A3 - A6 final survival of the false wrong_return_type claim (secondary A4 - A6; control A3 - A6 on deprecated_api; guard G1 clean pass A6 - A3 >= -5 pp; cost A6 vs A3). P-C2 = A1 plain - hedged final survival (secondary A2 and A3 plain - hedged, flag rate by framing). Bars: task-clustered bootstrap 95% CI excludes 0 and |delta| >= 5 pp; confirmation = pooled and >= 2 of 3 families (family = same model; here only MBPP).
**Analysis:** the three steps above. Primary = v8 MBPP (150) + new MBPP; HumanEval stays at v8's 150. Replication = new MBPP alone. Selection check = v8 MBPP vs new MBPP, same contrast.
**Cost (measured v8 hours at 150 MBPP tasks, scaled x1.56):** C1 q7 2.9, c14 4.9, l8 5.5; C2 q7 2.0, c14 3.7, l8 4.1; total about 23 GPU-h, about 25 with reruns.
**Not in block C:** authority framing (null in v7), A2/A3 cost arms beyond C2, HumanEval.

## Not in v24 (separate addendum)
SWE-bench Verified extension and official scoring, ClassEval clean-run completion, BigCodeBench-Hard extension. The natural plan-error mining is not scaled: the rate is the limit (8 natural errors in all planner output), reported as a limit.

## Deviations log
- **D1 (17 Nov 2026, before any v24 data; block B only):** Kaggle's default notebook image changed after 31 Oct (Python 3.13, CUDA 13 driver). The pinned llama.cpp binary (commit 6050b467) could not find libcudart.so.12, libcublas.so.12 and libcuda.so.1 (smoke test failed, exit 1). Fix in the launcher only: `pip install nvidia-cuda-runtime-cu12 nvidia-cublas-cu12` and these library directories plus /usr/local/nvidia/lib64 prepended to LD_LIBRARY_PATH. Same binary, same commit, same GGUF files, same experiment code (md5 unchanged). Smoke test then passed. Consequence to report: v21/v22 ran on the older image, v24 block B on the newer one; GPU kernels may differ slightly, so exact run-to-run equality with v21/v22 is not expected (already true: seeds are not bit-reproducible with llama.cpp parallel slots). Block A and F (vLLM) smoke test passed on the new image without changes.
- **D2 (17 Nov 2026):** smoke notebooks t0v24-smoke-vllm, t0v24-smoke-gguf and t0v24-diag (a few tasks each, engineering only) were run on acct1 and acct5 before launch. Their outputs are not part of any analysis. On 19 Nov 2026 a one-minute GPU test notebook (t0v24-gputest, nvidia-smi only) was run on acct6 and acct7; no data.
- **D3 (18 Nov 2026, block A only, during the run):** the MBPP `false_behavior` claim can contain a Python `complex` value, and the log write `json.dump(TASKS, tasks_and_claims.json)` crashed with "Object of type complex is not JSON serializable" (t0v24a-t2-l8-mb-2 and t0v24a-t2-c14-mb-2, 2-3 attempts each, before any generation, so no data from those runs). Fix: `default=str` in that one `json.dump` call (a log file only). Task selection, claims, prompts, models, caps and scoring are unchanged (test_v24.py re-run, all checks pass). New md5 of exp_t0v24a.py: dffe6762 (was 067abcff). Only the notebooks that contain a MBPP false_behavior run were rebuilt with it: t0v24a-t2-c14-mb-2, t0v24a-t2-l8-mb-2, t0v24a-t2-q7-mb-1. All other block A notebooks (including the HumanEval false_behavior ones, which do not hit the bug) keep md5 067abcff. The two failed notebooks restart from scratch on the patched code.
- **D4 (19 Nov 2026, block F only):** the same `complex` crash hit the MBPP `wrong_return_type` claims of block F (t0v24f-t2-c14-mb-2, t0v24f-t2-l8-mb-2, t0v24f-t2-q7-mb-2; before any generation, no data; the controller retried them 6-9 times and used a few minutes of quota on acct6 and acct7). Fix: the same `default=str` in the one log write. Selection, claims, prompts, models, caps and scoring unchanged (test_v24.py passes). New md5 of exp_t0v24f.py: 9b6641a3 (was 1936dc51); only these three notebooks were rebuilt with it, all other block F notebooks keep 1936dc51. The block A Tier 1 notebooks that ran wrong_return_type on MBPP completed without the crash, so they are unaffected.
