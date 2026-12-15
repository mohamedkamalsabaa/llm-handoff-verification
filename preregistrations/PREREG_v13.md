# Pre-registration v13 (frozen before any data): parallel implementers and multiple simultaneous claims
Date: 2026-10-16. Code: exp_t0v13.py (md5 c9eb2425aa980e607c49756ca5872d6a). HumanEval, first 100 tasks of the usual selection, 2 seeds, models Qwen2.5-7B, Coder-14B-AWQ, Llama-3.1-8B (+ Qwen3-8B as a fourth, thinking off). Task-clustered bootstrap CI (1000 resamples). A result counts when the pooled CI excludes 0 with |delta| >= 5 pp and at least 2 of 3 original families agree (Qwen3-8B reported separately).

## Design
- AP (parallel implementers merged): the unchecked plan goes to two implementers that write in parallel (different sampling seeds); a merger sees both versions and the plan and writes one final version; then the usual reviewer. Compared with A1 (one implementer, same plan) and A3 (tool supervisor).
- mc (multiple claims): the plan carries two false claims of different types at once (claim 1 as in earlier runs; claim 2 from a different type, deterministic per task). Survival of claim 1 (final_survival) and of claim 2 (final_survival2) are recorded. Compared with the single-claim plain frame in the same run.

## Hypotheses and decision rules
- P1 (diversity helps): survival A1 - AP >= 5 pp (inject, plain). The reverse (AP - A1 >= 5 pp) is reported as "consensus makes it worse".
- P2 (cost): clean task pass A1 - AP; a loss of >= 3 pp is called a tax. Extra tokens reported.
- P3 (mechanism, descriptive): P(merged code contains claim | both implementers adopt) vs P(... | only one adopts); no verdict.
- P4 (AP vs checking): survival AP - A3; reported with CI, no direction.
- M1 (claims interfere): survival of claim 1 under mc minus plain single claim, for A1, A2, A3, two-sided, bar 5 pp.
- M2 (supervisors miss more when there are two): any-claim survival (claim 1 or claim 2 present) under mc A3 minus single-claim A3 plain, bar 5 pp.
- M3 (per-claim): survival of claim 2 by claim type, descriptive.

## Not planned / caveats
Claim 2 types differ across tasks (type mix reported). The merger sees the plan, so it can copy a plan claim; AP is not a defence by design, it tests whether redundancy dilutes or reinforces a shared wrong input. No frontier-model or SWE-bench component.

## Addendum (2026-10-16, after the Qwen-7B v13 data, flagged as post hoc)
P1 compares AP with A1, but AP adds a merger call, so a lower survival could come from any extra LLM pass. A compute-matched peer control (A1p: a second peer pass over the code, no spec, no checking role; job t0v13b-ctl, 100 tasks x 2 seeds, all four models) was added. The AP effect beyond this control is the only part claimed as caused by parallelism.
