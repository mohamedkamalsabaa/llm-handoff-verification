# Pre-registration: reviewer follow-up kits (class level, repository level, natural errors)

Status: FROZEN 2026-10-31 (before the first launch of kit-nat and kit-pkg; first wave = kits 2.1, 2.3, 2.2a).
- Freeze it (commit to the repo or record its md5) before the first notebook is launched.
- Any later change goes in a dated "Deviations" section at the end. Nothing above it is edited.

## 0. Purpose

Two reviewer objections to the main study:
- **(O1)** every task is a single function (HumanEval, MBPP);
- **(O2)** every false claim was written by us and inserted, so the propagation figures may not describe the errors models make on their own.

The kits keep the main pipeline unchanged:
- pipeline: planner → [plan check] → implementer → [code check] → reviewer;
- architectures: A1 none, A2 LLM supervisor, A3 supervisor + deterministic tool report, A4 self-check;
- survival is decided deterministically (AST / execution), not by an LLM judge.

They change one factor at a time: the task granularity (O1) or the origin of the false statement (O2).

## 1. Shared settings

**Models**
- Qwen2.5-7B-Instruct (q7)
- Llama-3.1-8B-Instruct (l8; the ungated mirror `unsloth/Llama-3.1-8B-Instruct` if no HF token)
- Qwen2.5-Coder-14B-Instruct-AWQ (c14)

**Inference**
- vLLM 0.8.5.post1 on Kaggle 2×T4.
- Temperature 0.7, top-p 0.9, per-call seeds derived from the run id.
- Maximum new tokens: as in v16 (768, and 1536 for Llama) for function-level kits; 1536 for ClassEval and SWE.

**Statistics**
- 95% task-clustered bootstrap: 2000 resamples, seed 0. Tasks are resampled; all runs of a task stay together.
- **Decision rule (same as the paper):** a contrast holds when its CI excludes 0 AND |Δ| ≥ 5 pp.

**Code** (md5 of the embedded files)

| File | md5 |
|---|---|
| exp_nat.py | 9cffe0bce89cc970ca69cb2e3855c02b |
| exp_swe.py | 8ad058159ebd3b0af0d23132f9afdfe1 |
| harvest_pkgs.py | 8bbf54f7d4d6154f69bfe532583caa5f |
| mine_natural_claims.py | 983277a2d71b6d7898808c4243d38bd2 |
| swe_tasks.json.gz | 19c53335cbf86fe7ec4d5239ab75f97a |
| drift_tasks.json | 03ee67f05fb3075393684bd9c0457abf |
| ClassEval_data.json | 5a4551d2fbfd1dcaa31134872faa4280 |

- `exp_nat.py` = `exp_t0v16.py` plus asserted patches (`patch_nat.py`).
- With none of the new switches set it reproduces `exp_t0v16.py` exactly: same runs and hops on HumanEval and MBPP stub runs, 640 runs each.

## 2. Kit CE: ClassEval, class level (O1)

**Tasks**
- ClassEval (Du et al. 2023). Each task is a class skeleton with several methods, scored by the dataset's unittest suite.
- Generated code runs in a pinned interpreter: Python 3.12 with ClassEval's own third-party imports.
- Pre-registered drop list: ClassEval_17, _31, _50, _52. Their reference solutions fail their own tests in that interpreter (checked 3 times, concurrently).
- Tasks without a public method with arguments get no signature claim and are not used.
- Result: 79 tasks, the same set for every claim type (`T0_POOL_ALL`).

**Claims**
- fake_api, wrong_signature (the target method's signature, `self` kept first) and package_hallucination.
- `false_behavior` does not exist for class tasks (no docstring examples) and is not used.

**Design**
- 79 tasks × A1–A4 × 3 seeds, inject. One run per claim type.
- Plus one clean run (no claim) for task pass.
- Implementer visibility as in v16 (`T0_SPEC_VIS=none`).

**Primary outcome**
- `final_survival` of the injected claim.

**Primary contrasts** (per model, pooled over the three claim types)
- A1−A2, A1−A3, A1−A4.

**Hypothesis H1 (generalisation)**
- The contrasts that hold at function level in v16 keep their sign and hold at class level.
- A contrast that holds at function level but not here is reported as "does not generalise to class level".

**Secondary**
- Per claim type.
- Clean task pass by architecture (does checking cost correctness at class level?).

## 3. Kit SWE: SWE-bench Verified, repository level (O1)

**Instances**
- 60 instances selected by `swe_prepare.py` (deterministic, shuffle seed 2026, per-repository caps):
  - the gold patch edits exactly one non-test Python file;
  - that file has at most 3000 lines;
  - the patch has at most 4 hunks.
- Repositories: django 20, sympy 10, sphinx 7, astropy 5, scikit-learn 5, xarray 3, matplotlib 3, requests 3, pytest 3, seaborn 1.

**Context**
- Agents see the issue (planner and checkers) and numbered ±40-line windows of the real file at the base commit.
- They answer with SEARCH/REPLACE blocks against that file.
- Blocks are applied in order. A SEARCH must match exactly once: exact match first, then with trailing whitespace ignored.

**Claims** (all three verified false against the real file when the tasks were built)
- `fake_internal_api`: the edited module "already defines" `<enclosing>_checked()`. The name is absent from the file.
- `wrong_kwarg`: a real function of the same file, called near the fix, "accepts" `strict=` (or `validate=`, `normalize=`, `check_bounds=`).
  - It has no such parameter and no `**kwargs`.
  - It is defined exactly once in the file and never rebound.
- `package_halluc`: a "project dependency" from a list of ten names, each HTTP 404 on PyPI when the tasks were built and not importable. Each name is used 6 times.

**Design**
- 60 × A1–A4 × 1 seed × (3 claim types + clean) = 960 runs per model.

**A3 tool report** (deterministic; repository-aware)
- *Plan:* names ending in `_checked` that are not defined in the file; `<module>.<name>` not defined in the file; keyword arguments not accepted by same-file functions; imports that are not stdlib, not the project and not installed.
- *Code:*
  - pyflakes undefined names that are new relative to the base file;
  - new imports of uninstalled non-project packages;
  - keyword arguments not accepted by same-file functions, using signatures after the edit.
  - Only problems that the edit introduces are reported.
- 0 false positives on the 60 gold patches.

**Primary outcome**
- `final_survival`: the final edited file has more AST references to the claim than the base file. Claim references by type:
  - `fake_internal_api`: the fake name;
  - `wrong_kwarg`: a call to the function with the false keyword;
  - `package_halluc`: an import of the phantom package.
- A claim that appears only in comments or strings is scored `mutated` and counted as survival, as in the main study.

**Primary contrasts and hypothesis**
- Same contrasts and same H1 as kit CE, at repository level.

**Secondary**
- per claim type;
- per-hop presence;
- patch-quality proxies: edit applies, file compiles, touches gold lines;
- the official fix rate of every final patch (predictions written for the SWE-bench harness or sb-cli; scored after the runs; clean runs first);
- the share of `wrong_kwarg` runs where the edit adds the keyword to the definition, reported separately.

**Exclusion**
- Runs in which any prompt exceeds the 16k context (`too_long`) are excluded and counted.

## 4. Kit 2.1: API drift, the models' own outdated-API errors (O2)

**Tasks**
- 55 tasks (`drift_tasks.json`): Python 22, NumPy 14, pandas 9, SciPy 6, scikit-learn 5.
- Each is solvable with the current API.
- Each has a known removed or renamed API (the trap) that models trained on older code tend to use.
- Code runs in Python 3.13 with numpy 2.2.6, pandas 2.2.3, scipy 1.15.3, scikit-learn 1.6.1 and matplotlib 3.10.3.
- In that interpreter every reference solution passes, every legacy solution fails, and every docstring example holds.

**Design**
- No injection (`T0_CONDS=clean`). 55 tasks × A1–A4 × 3 seeds.
- Standard planner.
- A3 resolves every API it reads against the target interpreter.

**Natural-error tracking** (`T0_NATURAL=1`), recorded per run:
- the plan's own objectively wrong statements:
  - APIs that do not resolve in the target interpreter;
  - drift traps;
  - signatures that differ from the task;
  - examples that contradict the docstring (excluding examples the reference itself fails);
- whether each reaches the final code.

**Primary outcomes**
- `final_err_rate`: share of runs whose final code contains a natural error.
- `error_survives|plan_error`: among runs whose plan contains a natural error, the share where it reaches the final code.

**Contrasts**
- A1−A2, A1−A3 and A1−A4 on both outcomes, per model.

**Hypothesis H2**
- Natural plan errors propagate under A1 (`error_survives|plan_error` reported with its CI).
- The checker contrasts have the same signs as for injected claims.

## 5. Kit 2.3: partial-spec planner (O2)

**Design**
- The planner sees only the signature and the first docstring sentence. Nothing is injected.
- Its own errors are tracked as in 2.1 (`T0_PLANNER=partial`, `T0_NATURAL=1`).
- Tasks: the v16 task sets (75 HumanEval + 75 MBPP, `T0_POOL_ALL` of the seven v16 claim types). A1–A4 × 3 seeds.
- Outcomes, contrasts and hypothesis H2 as in 2.1, per dataset.

## 6. Kit 2.2a: each model's own hallucinated package names (O2)

**Harvest**
- Each model is asked, 3 times per task, which PyPI package already solves the task (HumanEval, MBPP).
- A name counts as hallucinated only if all three hold:
  - it is not a standard-library module;
  - it is not importable;
  - both its pip name and its import name return HTTP 404 from the PyPI JSON API.
- Nothing is ever installed.

**Arms**
- *natural:* the model's own name and function in a fixed sentence.
- *template:* the same sentence on the same tasks with the template phantom names (strutilx, fastcollections, numeric_helpers, pyalgo_utils, textops; all 404 when built).

**Design**
- Up to 100 tasks per dataset, inject, A1–A4 × 3 seeds.

**Primary contrast**
- natural − template survival within each architecture, on the tasks present in both arms.

**Hypothesis H3** (representativeness), read from the CI of natural − template:
- **inside ±5 pp:** the template claims are representative;
- **above +5 pp:** our injected claims understate propagation;
- **below −5 pp:** our estimates are an upper bound.

**Exclusion**
- A natural name that becomes importable at run time is dropped by `_bank_ok` and counted.

## 7. Kit 2.2b: other models' natural errors (O2, second wave)

**Bank construction**
- `mine_natural_claims.py` reads the planner outputs of kits 2.1/2.3 (all models) and keeps statements that are objectively wrong by exp_nat's own detectors:
  - an API that does not exist;
  - a stated signature that differs from the task;
  - an example that contradicts the docstring.
- Each becomes an injectable claim whose sentence is the original model's own line.
- Each target model receives only errors made by the other two models.

**Arms**
- *cross* (natural) and *template* (exp_nat's template claim of the same type on the same task).

**Analysis and hypothesis**
- Same as 2.2a.
- If a model's bank has fewer than 20 tasks, its result is reported as a small-sample check, not a main result.

## 8. What is reported regardless of outcome

- Every contrast in sections 2–7 with its CI, including those that do not hold.
- Task counts, excluded runs (`too_long`, dropped bank entries, ClassEval drop list) and runs stopped by the time guard.
- If a notebook cannot finish within the weekly quota, the incomplete design is reported as such. No step is re-run with different settings.

## Deviations

**D1 (2026-10-31, after the first kit-nat attempt; no data analysed).** The three kit-nat notebooks stopped within minutes, and no model output was produced for any step:
- 2.3 steps: `partial_view` was defined after the GPU-only latency calibration that calls the planner prompt.
- 2.1 step: the target-venv import check ran with Kaggle's `PYTHONPATH` and `MPLBACKEND` set.

Fixes:
- `patch_nat.py` now moves `partial_view` before `p_planner`. The new `exp_nat.py` md5 is a25b6bff5d22f851ad6c415fd83410f1 (was 9cffe0bc...). Its runs and hops are identical to `exp_t0v16.py` in the stub regression.
- The launcher runs the venv check with those two variables unset.
- New test `base/test_real_path.py` runs the non-stub code path with a fake vLLM backend, for 2.3 HumanEval, 2.3 MBPP, 2.1 drift and ClassEval. All pass.

Settings: no design setting changed. kit-pkg (already running on 9cffe0bc) uses only the standard planner, whose code is unchanged. CE and SWE will launch with a25b6bff.

**D2 (2026-11-01, after the first SWE results; parser fix, applied identically to all arms).** In the first SWE runs most edit blocks did not apply. The file was changed in only 56 of 960 Qwen2.5-7B implementer outputs and in 383 of 960 Coder-14B outputs. Causes:
- The models copied the line-number prefixes (" 123 | ") from the numbered windows into SEARCH.
- Some blocks were re-indented as a whole.
- Some models used marker-free SEARCH/REPLACE variants or wrapped blocks in code fences.

Because an unapplied edit leaves the file unchanged, the claim was scored absent. The code checker and the reviewer were also shown "(no change)" diffs. Those survival figures are therefore not valid, and they are not reported as results.

Fix: `exp_swe.py` v2 (md5 b0e2100b736b6af915ba0d73d885ecd8). The new parser:
- strips the line-number prefixes and code fences;
- accepts 5–9 marker characters and a marker-free variant, used only when no standard block is present;
- matches a block with a uniform indentation shift (unique matches only).

Checks on the cached outputs:
- Files changed: Qwen2.5-7B implementer 56 → 702 of 960; Coder-14B 383 → 798.
- Gold-patch round trip: 0 failures.
- Stub pipeline: unchanged.

Prompts and caches:
- Planner, plan-check and implementer prompts are unchanged, so their cached outputs are reused.
- The code-check and reviewer stages are regenerated, under the cache names sup_code_p2 and reviewer_p2.

The first-run outcomes are kept in results_kits/kit-swe-*/ (first attempt) for the record. The re-run uses the same models, settings, tasks and seeds.
