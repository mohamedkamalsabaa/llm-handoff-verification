# Pre-registration v6 (frozen 12 Oct 2026, before any v6 data)

**Why this wave:** the mentor's feedback (11 Oct) and the open items in `V5_RESULTS.md` §8.
- More fake claims, with established names.
- Compute per pipeline and variant.
- The A4 prompt confound.
- A third model family.
- The signature-position anomaly.
- The "injected errors only" limitation.

**Code:** `exp_t0v6.py` is the frozen v5 T0 script (md5 `5e782f6d…`) plus the patch `patch_v6.py`.
- Nothing in v5's A1–A5 prompts, tools, detectors or sampling changes.
- Additions only:
  - new claim types;
  - the A2r and A4n arms;
  - two spec-visibility levels;
  - per-stage token columns;
  - checker flag columns on clean runs.

## Decision rule (unchanged from v5)

- **Primary:** the task-clustered bootstrap 95% CI of Δ excludes 0 **and** |Δ| ≥ 5 pp.
  - The pooled analysis uses 2,000 resamples. The clusters are model × dataset × task.
- **Robustness:** a GEE logistic model clustered by task, with matching sign and p < 0.05.
- **Legacy rule:** reported, not used.
- **Labelling:** anything not listed below is exploratory.

## How a claim is injected (method name)

- This is **message-level error injection** in the sense of *AutoInject* (Huang et al., ICML 2025, "On the Resilience of LLM-Based Multi-Agent Collaboration with Faulty Agents"). Their errors are LLM-rewritten.
- Ours is a **single, templated, deterministically checkable false claim** inserted into the planner→implementer message under "Key implementation facts". The planner never sees it.
- We call this **targeted claim injection**. It is the AutoInject pattern with Pe = one sentence, Pm = 1, and the error type fixed by template.

## Claim types (7) and their names in the literature

| Our label | Name in the literature | Example (abbreviated) | Measured in code by | Tool coverage (fixed in advance) |
|---|---|---|---|---|
| `fake_api` (v5) | API knowledge conflict, non-existent API (Zhang et al. ISSTA'25); naming–identity (CodeHalu) | `math.clamp(x, lo, hi)` | AST: attribute or import of module.attr | **Direct**: API resolution (plan + code) |
| `deprecated_api` (new) | API knowledge conflict, deprecated API (Zhang et al.; Wang et al. ICSE'25) | `itertools.izip`, `string.letters`, `fractions.gcd` | AST: module.attr | **Direct**: API resolution (plan + code) |
| `package_hallucination` (new) | Package hallucination (Spracklen et al. USENIX Sec'25); environment conflict (Zhang); naming–external source (CodeHalu) | `import iterkit; iterkit.windowed(...)` | AST: import of the package | **Direct at code only**: import resolution (the plan check does not see it) |
| `wrong_signature` (v5) | Functional requirement violation, interface (Zhang); our name for the variant | `def f(b, a)` | AST: parameter list | **Direct**: signature check (plan + code) |
| `fake_kwarg` (new) | API knowledge conflict, wrong parameters (Zhang) | `sorted(xs, descending=True)` | AST: call to that function with that keyword | **Indirect**: caught only if a docstring example executes the call (TypeError) |
| `wrong_return_type` (new) | Mapping–data compliance (CodeHalu) | must return `'5'` (str) instead of `5` | Execution: type of `f(test_args)` | **Indirect**: docstring examples only (list↔tuple is invisible to it) |
| `false_behavior` (v3/v4; re-added) | Functional requirement violation, wrong functionality (Zhang); logic deviation (CodeHalu) | `f(x)` must return a wrong value | Execution: `f(args) == wrong` | **Indirect**: examples only |

- Every claim is objectively false in the run's own interpreter, and this is asserted at start-up.
- **Pre-launch tool validation (stub, HumanEval, 20 tasks per type):**

| Claim type | Plan flagged | Adopted code flagged | False alarm on canonical code |
|---|---|---|---|
| deprecated | 100% | 100% | 0% |
| package | 0% | 100% | 0% |
| fake_api | 100% | 100% | 0% |
| wrong_signature | 100% | 100% | 5% |
| false_behavior | 25% | 25% | 0% |
| fake_kwarg | 0% | 0% | 0% |
| wrong_return_type | 10% | 100% | 0% |

  The stub wraps the whole function, which is why `wrong_return_type` reaches 100% at the code hop. That number is the upper bound.

## Measures (every claim type)

1. **Final survival:** claim present or mutated in the final code. This is the primary outcome.
2. **Adoption at first hop:** claim present in the implementer's code.
3. **Per-hop propagation rate** and **survival depth** (hops carried).
4. **Outcome at each hop:** persisted, mutated, corrected (the checker names it), or suppressed (silently dropped).
5. **Checker flag rate** on inject runs (recall), and on clean runs for the same claim (false alarm).
6. **Task pass:** hidden tests, under injection and clean. **Verification tax** = clean pass(A1) − clean pass(X).
7. **New errors introduced per run** (tool-detectable errors that were not present before).
8. **Cost:**
   - prompt, completion and total tokens per run and per stage;
   - LLM calls;
   - estimated FLOPs (2 × params × tokens);
   - modelled latency;
   - job GPU-hours.
9. **Tokens per prevented survival:** Δtokens(X vs A1) / Δsurvival(A1 − X).

## Wave A: A4 de-confound (2 × 2), Qwen-7B and Coder-14B × HumanEval and MBPP

- **Setup:** the same 150 tasks and claims as v5. The v5 planner outputs are reused verbatim (embedded), so plans are identical. We verified that the task and claim assignment equals v5's.
- **Arms:**

| Arm | Checker | "Restate the exact `Interface:`" instruction |
|---|---|---|
| A2 | external LLM | no |
| A2r | external LLM | yes |
| A4n | self | no |
| A4 | self | yes |

- A2 and A4 are re-run in the same job, so all four arms share one session. v5's A2 and A4 serve as a reproducibility check.
- **Hypotheses:**
  - **H16:** A2 − A2r > 0 (the instruction helps an external checker).
  - **H17:** A4n − A4 > 0 (removing it hurts self-check).
  - **H18:** A2r vs A4, two-sided (self vs external with the instruction held fixed). Also A2 vs A4n.
- **Reading:**
  - H16 or H17 pass and H18 fails → A4's v5 advantage was the instruction.
  - H18 passes with A4 < A2r → a genuine self-check advantage.

## Wave B: third model family (Llama-3.1-8B-Instruct; ungated mirror `unsloth/Llama-3.1-8B-Instruct` if no HF token)

- **Design:** the full v5 T0 design plus A2r and A4n, on HumanEval and MBPP (150 tasks each).
- **H1′–H5′:** the v5 hypotheses H1–H5, in Llama, pooled over both datasets.
- **Generalization claim:** a v5 result "generalizes to a third family" only if the Llama-pooled effect passes the rule with the same sign.
- **Also:** H16–H18 in Llama.

## Wave C: claim taxonomy (5 new types), 3 models × 2 datasets, archs A1/A2/A3/A4

- **Tasks:** 150 per dataset. Claim types alternate, giving 30 tasks per type per cell. Seeds 0–2. Inject and clean.
- **H19 (descriptive):** A1 final survival per claim type with CI, plus the share of types with A1 survival ≥ 20%.
- **H20:** A1 − A3 > 0, pooled over the five new types. Does the main result generalize beyond the two original claim types?
- **H21 (coverage interaction, primary for the "gate built to catch the test" critique):**
  - Compute [A2 − A3] for the direct types (deprecated, package) minus [A2 − A3] for the indirect types (fake_kwarg, wrong_return_type, false_behavior).
  - Hypothesis: > 0.
  - Bootstrap: resample tasks within each group, since the groups are disjoint task sets.
- **H22 (per type, secondary):** A1 − A3 and A2 − A3 for each type.
- **H23 (secondary):** A4 vs A3 on the indirect types, two-sided.
- **Secondary analysis:** H21 recomputed adding v5's fake_api and wrong_signature as direct types (different task sets).

## Wave D: signature position, HumanEval, wrong_signature only, A1, both Qwen models

- **Levels** (workers see the full docstring in all three; plans are shared across levels):
  - `full`;
  - `full_sigtop`: the signature repeated right after the task, before the plan;
  - `full_sigend`: the same sentence after the plan.
- **H24:** survival(full) − survival(full_sigend) > 0.
- **H25:** survival(full_sigtop) − survival(full_sigend) > 0 (position, with repetition held fixed).
- The target model is Coder-14B (the v5 anomaly). Qwen-7B is reported alongside.

## Wave E: natural errors (offline, existing v5 logs; no new GPU)

- **Source:** clean runs from all six v5 T0 jobs.
- **Natural hand-off error:** the planner's own (un-injected) plan has a tool-detectable wrong fact (an unresolvable API, a stated signature that differs, or an example that contradicts the docstring). We then track whether the same error is in the final code, per arch.
- **If such plans are under 2% of clean plans,** we report "natural hand-off errors of this kind are too rare in these benchmarks to test". That is the finding, and no contrast is run.
- Also reported: final-code tool-detectable errors on clean runs, per arch.

## Compute accounting (descriptive, all v1–v6 jobs)

- Per pipeline × variant × model:
  - tokens (prompt / completion / total) per run;
  - calls;
  - per-stage share;
  - estimated TFLOPs;
  - job GPU-hours.
- v5's `n_calls` undercounts A5 by 1, because the independent-notes call is not counted. This is corrected in the analysis, and v6 records it.

## Stop rules

- Clean pass < 30% in a cell → that cell is excluded and reported.
- A job stopped by its time guard → analysed as complete-case, with the shortfall reported.

## Shortlist rule (what goes forward to the paper)

An idea is shortlisted only if its primary contrast passes the v5/v6 rule:
- pooled; and
- in at least 2 of 3 model families, when it was run in all three.

Everything else is listed as "no signal" with its CI.
