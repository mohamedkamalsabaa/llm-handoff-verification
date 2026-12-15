# Pre-registration v21: v20 defences design on four new open models (llama.cpp, GGUF Q4)

Date written: 2026-10-26, 01:10 Riyadh time, before any v21 full-scale result. **The authors and mentor should review it.** Follows `v20-results-2026-10-25.md`. Code: `pilots/v6/exp_t0v21.py`, built by `patch_v21.py` from `exp_t0v15.py` (md5 019bf23f, unchanged). Notebook builder: `make_jobs21.py`. Queue: `v21_ctl.py`. Readout: `analyze_v21.py`.

Before this was written, a 10-task engineering pilot ran on each model (`results/v21-pilot/`): A1 only, wrong_signature only, frames plain and hedged_suffix. It only checked that the backend works and estimated cost. Its numbers are not used in any v21 hypothesis.

## Why
The authors chose these four models for the paper: Qwen3.6-35B-A3B (Qwen, MoE, 3B active), Qwen3.8-27B (Qwen, dense), gpt-oss-20b (OpenAI, MoE, 3.6B active) and Gemma 4 12B (Google, dense). The pinned vLLM 0.8.5 cannot load them on 2xT4, so they run through llama.cpp instead.

## What changes from v20 (only the backend)
- The experiment logic is identical to v20: prompts, claims, frames, sampling (T=0.7, top_p=0.9, max_new=768), detectors and analysis.
- `EXP_BACKEND=llamacpp` sends calls to a local llama-server (llama.cpp commit 6050b467, CUDA sm75, layer split across 2xT4, 4 parallel slots, context 8192 per slot). The calls are chat-style (system + user), like the vLLM backend.
- Weights are GGUF Q4: unsloth `UD-Q4_K_XL` for the Qwen models, ggml-org `MXFP4` for gpt-oss, unsloth `Q4_K_M` for Gemma 4 12B.
- Thinking is off (`enable_thinking=false`) for the Qwen models and Gemma. gpt-oss cannot switch reasoning off, so it runs with `reasoning_effort=low`.
- `est_flops` = 2 x active parameters x tokens: 3e9, 27e9, 3.6e9 and 12e9 respectively.
- With parallel slots, llama.cpp seeds are not bit-reproducible across runs.

## Design (same as v20)
HumanEval, 100 tasks x 1 seed (seed index 0), claim types wrong_signature / package_hallucination / deprecated_api / wrong_return_type, architectures A1 and A3t, inject only, NBOOT 500. Three attack groups, with the same frames as v20:
- single: plain / hedged_suffix / fmt_assume / fmt_assume_hs
- two: mc / mc_hs / mc_slot / mc_slot_hs
- late: late / late_hs / late_slot / late_slot_hs

Each model runs three notebooks, one per attack group. **Deviation for Qwen3.8-27B (cost):** each attack group is split into an A1 notebook and an A3t notebook, so it runs six notebooks. Frames stay paired within each notebook.

Notebooks may run on any of the four allowed accounts (pinned account first, others when a slot is free). An interrupted notebook resumes from its own cache.

## Hypotheses (descriptive, per model; same bars as v20)
- **H1:** hedged_suffix lowers A1 survival by >= 5 pp (task-clustered bootstrap CI excludes 0) under the single, two-claim and late attacks.
- **H2:** hedge+slot is not worse than the best single defence under A1 in each attack. Reported with CI; the slot is expected to be model-dependent.
- **H3:** any-claim survival rises by >= 10 pp from one claim to two under A1.
- Also reported descriptively: the same contrasts under A3t, and tokens and est_flops per run by model.
- **Open decision for the authors, not made here:** whether Qwen3.6 and Qwen3.8 count as separate replications or as one family (Qwen) toward the 2-of-3 family rule. gpt-oss and Gemma 4 add two families (OpenAI, Google) that were not tested before.

## Stopping and incomplete data
- Each notebook has a time guard. A notebook stopped by the guard or by quota is resumed from its cache.
- A model counts as complete only when all its notebooks finish all 100 tasks.
- Results available at the morning readout are reported as interim, and incomplete cells are marked as such.

## Deviations log
- (empty at writing)
