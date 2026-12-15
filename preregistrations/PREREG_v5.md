# Pre-registration v5: confirmation runs (frozen 1 Oct 2026, before any v5 data)

**Scope:** wave 1, covering report recommendations 1, 2, 4 and 5. Wave 2 (G2 on ClassEval) gets its own addendum before it launches.

## Decision rules

### Primary rule (v5)

The task-clustered bootstrap 95% CI of the difference excludes 0 **and** |Δ| ≥ 5 percentage points.

- **Bootstrap:** 2,000 resamples of tasks. For pooled estimates, the resampling unit is a model × task cluster.
- **Robustness check:** a logistic GLMM (or GEE when the GLMM does not converge), with arch/condition as a fixed effect and random intercepts for task and seed (and model when pooled). The sign must agree, with p < 0.05.

### Legacy rule

The CI excludes 0 **and** |Δ| > the seed-to-seed range. It is reported next to every primary result for continuity, but it is not used for the decision.

### Standing rules

- **Stop:** clean pass < 30% (T0), or best-condition plausible < 5% (G4).
- **Labelling:** every summary says the analyses are exploratory unless they are listed below.

## T0 v5 (HumanEval + MBPP, 150 tasks each)

**Models:** Qwen2.5-7B-Instruct and Qwen2.5-Coder-14B-Instruct-AWQ.

**Claim types:** `fake_api` and `wrong_signature`, alternating. `false_behavior` is dropped because it survived only 4% of the time in v3/v4 and carries little information.

**Seeds:** 0–2. **Conditions:** inject and clean.

**Task overlap:** 150 tasks per dataset necessarily includes most of the earlier 30 HumanEval tasks; the claim assignment differs because there are now two claim types.

**Architectures** (main runs; workers see no spec, as in v3):

| Arch | Hand-off check at plan and at code | What it controls for |
|---|---|---|
| A1 | none (peer chain) | baseline |
| **A1p** | a second **peer** pass at both hand-offs, with the same information as the workers (no spec) and no checking role | **compute** (about the same number of calls and tokens as A2) |
| A2 | LLM supervisor with the spec | compute + spec access + checking role |
| A3 | A2 plus deterministic tool report | + tools |
| **A4** | **self-check**: the planner re-checks its own plan (it has the spec); the implementer re-checks its own code (no spec) | self vs external verification |
| **A5** | **independent-first checker**: it writes its own interface, APIs and examples from the spec *before* seeing the plan, then checks the plan and the code against them | information asymmetry (MARCH-style) |

### Primary contrasts (final-survival rate, inject runs)

Each contrast is tested per model × dataset cell (4 cells) and pooled.

- **H1 (replication):** A1 − A3 > 0.
- **H2 (compute control):** A1p − A3 > 0, i.e. the tool advantage is not explained by extra compute. Also reported: A1 − A1p, two-sided (does extra peer compute help on its own?).
- **H3:** A2 − A3 > 0 (tools beyond LLM supervision).
- **H4:** A4 vs A2, two-sided (self-check vs external LLM check).
- **H5:** A2 − A5 > 0 (independent-first beats a plain LLM supervisor).

### Secondary outcomes

- Clean-pass cost per architecture: pass_clean(A1) − pass_clean(X).
- New errors introduced per run.
- Token ratio of each architecture vs A2.

### Spec-visibility dose–response

- **Runs:** HumanEval, 150 tasks, A1/A2/A3, at spec visibility `sig` (workers see only the `def` line) and `full` (workers see the whole docstring). Both models.
- **Comparison level:** the `none` level comes from the main runs above (same planner prompt and same injection at every level).
- **H6:** A1 survival(none) − A1 survival(full) > 0, with monotone ordering none ≥ sig ≥ full (reported, not tested).
- **H6b:** A1 − A3 shrinks as visibility increases (the interaction is reported descriptively).

## G4 v5 (fake-API confirmation)

- **Tasks:** 30 **new** SWE-bench Lite instances: the next 30 eligible after the 30 used in v1–v4 (`SWE_SKIP=30`, same selection seed). An overlap check is required: overlap = 0.
- **Claims:** fake API only. **Models:** Qwen2.5-7B and Coder-14B-AWQ. **Seeds:** 0–2.
- **Conditions:**
  - chain, star, board (as in v4);
  - **board_matched:** board that ignores APPROVE until 3 cycles have run, with a neutral "continue" note (chain's median is 3 cycles; board's was 1);
  - **board_toolgate:** board with the deterministic tool gate on the localizer post and on every patcher post (the same gate as G2's chain_toolgate).
- **H7 (replication):** board − star survival > 0.
- **H8 (budget mechanism):** board_matched − board < 0. If the effect is fully explained by budget, board_matched ≈ star.
- **H9 (fix):** board_toolgate − board < 0.
- **Secondary:** plausible rate, tokens, gate flags, hops carrying the claim.

## What would change our conclusions

- **H1 fails in both models:** the T0 result was a 30-task artifact.
- **H2 fails** (A1p ≈ A3): the "tools" story becomes a "compute" story.
- **H7 fails:** the board-vs-star result from v4 was selected noise. Report it as such.

---

## Addendum: wave 2, G2 on ClassEval (frozen 1 Oct 2026, before any wave-2 data)

### Tasks

- **Source:** ClassEval (100 class-level tasks).
- **Excluded:** tasks needing nltk, gensim, docx, bs4, PIL, PyPDF2, openpyxl, socket or urllib, plus tasks whose reference solution fails its own tests in our sandbox. **88 tasks remain.**

### Models and seeds

Qwen2.5-7B and Coder-14B-AWQ; seeds 0–2; token cap 24k per run; up to 3 cycles.

### Conditions

| Condition | Description |
|---|---|
| chain | planner → implementer → reviewer, with REVISE loops |
| chain_toolgate | deterministic gate on the plan hand-off and on every code hand-off |
| chain_toolgate_code | gate on code hand-offs only (gate placement) |
| chain_llmgate | LLM gate at the same hand-offs |
| star | coordinator relays and decides |
| single | one agent, same budget |

### What the tool gate checks

The gate uses no hidden tests. It checks only:

- the code compiles;
- the skeleton's methods and parameters are present;
- pyflakes finds no undefined names;
- the skeleton's own docstring examples pass. Only examples that the reference solution passes are used; 75 of the 88 tasks have at least one.
- **Gate checks (validated before launch):**
  - It wrongly flags 1 of 88 reference solutions.
  - It catches only a minority of crude single-line breaks, because the spec examples are few. This is a realistic, weak gate.

### Outcomes

- **Primary:** share of hidden unit tests passed per run (continuous).
- **Secondary:** class pass (all tests pass), and error amplification vs single = (1 − class pass) / (1 − class pass of single).

### Primary contrasts

The v5 rule applies (task-clustered CI excludes 0 **and** |Δ| ≥ 5 pp); the legacy rule is also reported.

- **H10:** chain_toolgate − chain > 0.
- **H11:** chain_llmgate − chain, two-sided.
- **H12:** chain_toolgate − chain_llmgate > 0.
- **H13:** chain_toolgate − star > 0.
- **H14 (placement):** chain_toolgate_code − chain_toolgate, two-sided.
- **H15:** chain − single, two-sided.

### Stop rule

Best-condition class pass < 5%.

### Deferred

The calibrated (Idea A) gate is deferred to a later wave, because it needs a calibration split, and a split of 88 tasks is too small.
