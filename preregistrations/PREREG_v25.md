# Pre-registration v25: SWE-bench extension and ClassEval clean-run completion (frozen 26 Nov 2026, before any v25 data)

## Purpose
Close two sample-size gaps listed in prereg-v24 "Not in v24": (1) kit SWE has only 60 instances and 1 seed; (2) the ClassEval clean runs (task pass without a claim) of q7 and l8 stopped at their time guard. No hypothesis, prompt, model, cap or bar changes: the design is that of prereg-kits-reviewer-objections.md (sections 2 and 3, deviations D1 and D2 included).

## A. ClassEval clean-run completion (kit CE, secondary outcome only)
- Resume of kit-ce-q7 (attempt r1 ended "failed (exit 1)": time guard, then a post-processing error on an empty table) and kit-ce-l8 (r1 "stopped by time guard - resume"). New attempts kit-ce-q7-r2 (acct4) and kit-ce-l8-r2 (acct2) restore the step caches from r1 and continue; same notebook, same step budgets, same code (exp_nat.py a25b6bff). Pushed 26 Nov 2026. Resume is scheduling, not a deviation.
- Outcome: clean task pass by architecture (does checking cost correctness at class level?), per model; c14 is already complete (A1 20.3, A2 14.3, A3 19.8, A4 12.2 %).

## B. SWE-bench Verified extension (kit SWE, repository level)
- **New instances.** swe/swe_prepare_ext.py (md5 29f4a3e9) = swe_prepare.py's builder on the same shuffled stream (seed 2026), instances of swe_tasks.json.gz skipped, per-repository caps raised (CAP2, counted over old + new: django 45, sympy 20, sphinx 12, matplotlib 10, scikit-learn 10, astropy 8, xarray 8, pytest 8, pylint 4, requests 4, seaborn 2, flask 1), claim and package index continuing at 60. Target 90; **the eligible pool gave 69** (rejected: 60 no same-file callee without **kwargs in the windows, 37 not a single-file source patch, 15 file too long, 5 hunks). Total = 60 + 69 = **129 instances** (not 150). By repository: django 25, sympy 10, matplotlib 7, xarray 5, scikit-learn 5, sphinx 5, pytest 5, astropy 3, pylint 3, requests 1. Each instance has the three claim types (fake_internal_api, wrong_kwarg, package_halluc), all verified false against the real file when built.
- **Build.** The notebook source is limited to about 1 MiB (a single 69-instance notebook was refused with HTTP 400), so the 69 instances are split in two files, order kept: swe_tasks_ext_a.json.gz (first 35, md5 6e6cf678) and swe_tasks_ext_b.json.gz (last 34, md5 c6530924). One notebook per model and part: kit-swe2a-{q7,l8,c14} (acct3, acct5, acct1) and kit-swe2b-{q7,l8,c14} (acct6, acct7, acct4); step budget 6 h each; resume on the same account if stopped. Builder make_jobs_kits_swe2.py. All six pushed 26 Nov 2026.
- **Design.** exp_swe.py v2 (md5 b0e2100b, the D2 parser), unchanged. 69 instances x A1-A4 x 1 seed x (3 claim types + clean) = 828 runs per model; models Qwen2.5-7B, Llama-3.1-8B, Qwen2.5-Coder-14B-AWQ.
- **Hypotheses and bars (unchanged).** H1 at repository level: A1-A2, A1-A3, A1-A4 per model; holds when the 95% task-clustered bootstrap CI (2000 resamples, seed 0) excludes 0 and |delta| >= 5 pp.
- **Analysis (analyze_swe2.py).** (1) Primary: old 60 + new 69 pooled (129 instances). (2) Replication: new 69 alone, same bars. (3) Selection check: old minus new, independent bootstrap; a difference above 5 pp with CI excluding 0 is reported. (4) Secondary: per claim type, per-hop presence, edit applies / compiles / touches gold lines, wrong_kwarg adds the keyword to the definition. Runs with prompts over the 16k context (too_long) are excluded and counted.
- **Not done: official SWE-bench fix rate.** Scoring needs the SWE-bench harness (Docker) or sb-cli with an API key; neither is available in the Kaggle or laptop session. The paper reports edit-validity proxies and makes no fix-rate claim.

## C. BigCodeBench-Hard extension
Not run in v25. The 69 dropped tasks need packages (sklearn, requests, seaborn, nltk, ...) missing from the pinned sandbox, which changes the execution environment and the v18 harness; the paper reports BCB-Hard as 79 of 148 tasks with the drop reason (limit).

## Deviations
- **D-v25-1 (27 Nov 2026, scheduling only).** kit-swe2b-l8 on acct7 stayed QUEUED for more than 5 h without starting. The identical notebook (same code, same data file swe_tasks_ext_b, same parameters) was re-pushed on acct2 as kit-swe2b-l8-alt (key in kits_state.json) and ran to COMPLETE; its output is the Llama part b used in the analysis. The queued acct7 copy cannot be cancelled; if it runs, its output is ignored (only the first completed copy is used). No change to design or bars.

## Results (27 Nov 2026; analyze_swe2.py, results_kits/_analysis/swe2_readout.txt)
All six notebooks complete (3,312 new rows; no run excluded as too_long). Final survival of the injected claim, contrasts A1-A2 / A1-A3 / A1-A4, 129 instances per model:
- Qwen-7B: +18.6 / +19.1 / +9.0, all hold; Coder-14B: +26.4 / +25.6 / +26.1, all hold; old-new differences include 0.
- Llama-8B: +0.0 [-4.7, +4.7] / **+5.4 [+1.3, +9.3] (holds)** / -2.8 [-7.5, +2.1]. New 69 alone: -1.4 / +2.4 / -5.8 (none holds); old-new +3.1 / +6.5 / +6.4, all CIs include 0. The interim reversal seen on the first 35 new instances did not persist on the full 69. Llama's edit rate is low (changed 21-34 %), so A1 survival is only 12.1 % and A2 is 12.1 % too.
- Edit validity (clean and inject, all archs): Coder-14B changed 77-88 %, compiles 93-96 %; Qwen-7B changed 73-85 %, compiles 85-91 %; Llama-8B changed 22-34 %, compiles 89-93 %.
- Reading: the repository-level effect replicates on both Qwen-family models (new instances alone and pooled). In Llama-8B only A1-A3 holds, marginally, and A1-A2, A1-A4 do not hold; this is reported as a model-dependent result. Official fix rate not scored.
