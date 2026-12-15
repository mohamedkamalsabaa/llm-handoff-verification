# Pre-registration v20: defences on a larger open model (Qwen3-32B-AWQ)

Date written: 2026-10-25 (before any v20 result). Follows `v19-results-2026-10-25.md`. Code: `pilots/v6/exp_t0v15.py` (md5 019bf23f, unchanged), builder `make_jobs20.py`.
Why: the frontier-model lead (Gemini free tier) failed on HTTP 429. The largest open model that fits two T4 GPUs with the pinned vLLM 0.8.5 is Qwen3-32B-AWQ (thinking off, same code path as the Qwen3-8B and Qwen2.5-32B-AWQ runs). Zero cost if the Kaggle quota allows.

## Design
HumanEval, 100 tasks x 1 seed (seed index 0), claim types wrong_signature / package_hallucination / deprecated_api / wrong_return_type, archs A1 and A3t, inject only. Three notebooks (slugs t0v20-q32b-single, -two, -late), frames as in the v15 factorial: plain / hedged_suffix / fmt_assume / fmt_assume_hs; mc / mc_hs / mc_slot / mc_slot_hs; late / late_hs / late_slot / late_slot_hs.

## Hypotheses (descriptive; Qwen3-32B is a replication, not a family, and does not count toward the 2-of-3 rule)
- H1: hedged_suffix lowers A1 survival by >= 5 pp (CI excludes 0) under the single, two-claim and late attacks (as on Qwen3-8B, Qwen-32B, and the three families).
- H2: hedge+slot is not worse than the best single defence under A1 in each attack; reported with CI. The slot is expected to be model-dependent.
- H3: any-claim survival rises from one claim to two under A1 (>= 10 pp).
- Not tested here: true-fact cost, supervisor A1-A4 variants, second seed.

## Deviations log
- (empty at writing)
