# prereg-v24 deviation D5 (26 Nov 2026): MBPP wrong_return_type rerun, block A Tier 1

**Found by:** the 26 Nov readout showed wrong_return_type with only 231 new units (HumanEval 77 tasks x 3 models); MBPP was missing.
**Cause:** the same `complex` JSON bug as D3/D4 (`json.dump(tasks_and_claims.json)`). The three block A Tier 1 notebooks that held the MBPP wrong_return_type run each crashed on it and still finished the other claims in the notebook: t0v24a-t1-q7-mb-1 (crashed on its third run, after wrong_signature and package_hallucination), t0v24a-t1-c14-mb-2 and t0v24a-t1-l8-mb-2 (deprecated_api finished; wrong_return_type crashed first). Logs contain the "complex is not JSON serializable" traceback; no wrong_return_type MBPP rows exist in results/t0v24a-*.
**Correction:** the last sentence of D4 ("block A Tier 1 notebooks that ran wrong_return_type on MBPP completed without the crash") was wrong. It was based on the notebooks finishing, not on their per-claim outputs.
**Fix (scheduling plus the existing D3 patch, no change to design):** three new notebooks, one MBPP wrong_return_type run each, exp_t0v24a.py md5 dffe6762 (the D3 patched code), same parameters as the block A MBPP runs (T0_SKIP=75, T0_NTASKS=299, 3 seeds, A1-A4, inject, T0_POOL_ALL = all 7 claim types, same caps and models). Slugs and accounts: t0v24a-t1-c14-mb-3 (acct1), t0v24a-t1-l8-mb-3 (acct2), t0v24a-t1-q7-mb-3 (acct3). Estimated 2.0 (q7), 3.8 (c14), 3.9 (l8) GPU-h. Pushed 26 Nov 2026 about 18:10 Riyadh.
**Reporting:** block A wrong_return_type rows stay HumanEval-only in any table built before these runs finish; once pulled, they are pooled with the old 75 MBPP tasks under the same bars. Code: make_jobs24r.py.

## Result (26 Nov 2026, evening)
All three D5 reruns finished COMPLETE: 3588 rows and 299 MBPP tasks each (3 models x 299 tasks x 3 seeds x A1-A4). Pooled with the old 75 MBPP tasks (Block A, wrong_return_type, 1578 units):
- Survival (old / new / all): A1 64.5 / 67.1 / 66.3; A2 37.2 / 40.6 / 39.6; A3 35.0 / 37.1 / 36.5; A4 24.8 / 23.7 / 24.0.
- A1-A2 +26.7 [+24.4, +29.1]; A1-A3 +29.8 [+27.5, +32.1]; A1-A4 +42.3 [+40.0, +44.6]; A3-A4 +12.5 [+10.7, +14.2]; A2-A3 +3.1 [+1.5, +4.6] (below the 5 pp bar). All of A1-A2, A1-A3, A1-A4 and A3-A4 hold.
- Old-new selection check: A1-A2 +0.9 [-4.4, +6.4], A1-A3 -0.5 [-5.7, +4.9], A1-A4 -3.6 [-8.6, +1.3]. No selection effect.
- Family rule (A1-A3): **3/3 models** (Qwen-7B, Coder-14B, Llama-8B). Before D5 it was 2/3.
- Pooled SE 2.25 -> 1.18; MDE80 6.3 -> 3.3 pp.
- Block F post-check for wrong_return_type: A2 +2.1 [+0.8, +3.4], A3 +3.1 [+1.9, +4.4] (units 1578); under the 5 pp bar, so it does not hold.
Output: results/v24_analysis.txt (analyze_v24.py all).
