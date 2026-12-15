# Pre-registration v29: specification visible to the workers, and a spec-aware peer control (frozen 6 Dec 2026, about 02:00 Riyadh time, before any v29 data)

## Motivation (from the 5 Dec review of the manuscript)
1. In the main design the implementer and the reviewer see only the plan. A reader can take RQ1 to mean "blind agents follow their only source". Block S measures survival when they also see the task statement.
2. A2 and A3 combine a checking role with access to the specification, so A1-A2 and A1-A3 do not isolate the checking instruction. A1p (the earlier peer control) did not see the specification. Block P adds A1s: a peer pass at both hand-offs that sees the full task statement but has no checking instruction.

## Design
- **Code:** `exp_t0v29.py` = `exp_t0v16.py` (balanced-design harness) + arch `A1s` (built by `patch_v29.py`, md5 75c44339d0521b2cabfe0bad5ea024db). A1s prompts are the A1p peer prompts with the full task statement in place of the worker view: "Improve the plan / the implementation if needed", no "check for incorrect facts".
- **Plans:** the planner caches of the t0v16 balanced design are embedded, so every run uses the same seed-0 plan and the same injected claim as the balanced design.
- **Tasks:** the balanced-design set (75 HumanEval + 75 MBPP, `T0_POOL_ALL` over the seven claim types). Seed 0 only. Inject only.
- **Claim types:** wrong_signature, package_hallucination, wrong_return_type (the three with non-floor survival).
- **Models:** Qwen2.5-7B-Instruct, Qwen2.5-Coder-14B-Instruct-AWQ, Llama-3.1-8B-Instruct (unsloth mirror, as before). vLLM 0.8.5.post1, T = 0.7, top-p = 0.9, caps 768 (Qwen) and 1,536 (Llama), as in the balanced design.
- **Block S (spec visible):** `T0_SPEC_VIS=full`; archs A1, A2, A3. 150 x 3 claims x 3 archs x 3 models = 4,050 runs.
- **Block P (spec hidden, as in the main design):** archs A1, A1s, A2. 4,050 runs.
- Total 8,100 runs, 12 notebooks (`make_jobs29.py`).

## Hypotheses and analysis
Unit = model x task (one seed). Paired task-clustered bootstrap (2,000 resamples), 95% CI. Decision rule as before: CI excludes 0 and |delta| >= 5 pp, per model and pooled. Both the preregistered survival definition (present or altered) and the refined definition of the sensitivity analysis are reported.
- **S-H1 (primary):** A1 survival is lower with the specification visible: A1(block P, hidden) - A1(block S, visible) > 0, per claim type. Both blocks run in the same wave on the same plans.
- **S-H2:** A1-A3 with the specification visible is still supported for wrong_signature and package_hallucination (direction > 0).
- **S-H3 (descriptive):** A1-A2 and A2-A3 with the specification visible.
- **P-H1 (primary):** A1s - A2 > 0: with equal access to the specification, the checking instruction lowers survival more than a peer pass.
- **P-H2 (descriptive):** A1 - A1s: the effect of a spec-aware extra pass without a checking role.
- Cost: tokens and calls per run for A1s vs A2. Task pass reported for every arch.
- Reproduction check: block P A1 and A2 against t0v16 seed 0 (same plans); any cell more than 5 pp apart is reported as a caveat.

## Stop and deviation rules
- A notebook stopped by quota or error is resumed from its cache on another account (controller `v29_ctl.py`).
- Cells short of 150 tasks are analysed complete-case and the shortfall is reported.
- Any change to code, prompts, models or caps after launch is a deviation and is listed with its reason.
- These runs come after the review of 5 Dec and after the paper's main analyses; in the paper they are labelled as a preregistered follow-up added in revision.

---

## Results (added after the runs, 6 Dec 2026)
Readout: `data/analysis_outputs/v29_readout.txt` (`code/analysis/analyze_v29.py`).
- 12 notebooks, all exit code 0; 8,100 runs. Block P reproduces t0v16 seed 0 within 4.0 points in all 18 cells.
- S-H1: holds for wrong signatures (+36.0 [30.7, 40.9], 3 of 3 models); package hallucinations +7.8 [2.2, 13.1] (one model); wrong return types +2.4 [-1.8, 6.9], not supported.
- S-H2: holds for all three claim types in all three models.
- P-H1: holds only for package hallucinations (+6.0 [2.9, 9.1]).
- No deviation from the design. Some notebooks waited in the Kaggle queue and identical copies were started on other accounts; for each job the first copy that finished is used (see `DEVIATIONS.md`).
