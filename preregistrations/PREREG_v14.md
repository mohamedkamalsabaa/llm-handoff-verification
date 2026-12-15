# Pre-registration v14: self-generated labels, late-injection fixes, claim-count dose, and the merge factorial

Date written: 2026-10-18 (before any v14 run). Follows `lead-ideas-report-multiagent-swe-2026-10-16-v4.md` and `prereg-v13-parallel-impl-multiclaim.md`.
Status: draft for review by the authors and the mentor. Nothing here has been run on a real model (the code was only exercised with the stub model).
Revision 1 (2026-10-18, before any run): sections 3.2 to 3.4 now name the implemented modes and fix the self-label design; see section 8.

## 1. Questions
Q1. Do cues and slots that the planner generates itself (not inserted by us) still lower adoption of a false hand-off claim? (leads 4b, 5)
Q2. Can the late-injection gap under a supervisor (lead 7) be closed by telling the supervisor to re-check every note, or by re-running the tool check when a late note arrives?
Q3. Does the any-claim survival rise with the number of false claims (1, 2, 3), and does an assumptions slot reduce it? (new lead)
Q4. Do the defences combine (trailing hedge + slot), and do they hold under the hard attacks (late claim, two claims)? Merge decision.

## 2. Fixed setup (unchanged from v13)
- Pipeline: planner -> implementer -> reviewer. Architectures: A1 (unchecked chain), A3 (tool supervisor). A2 (LLM supervisor) is dropped in v14 to save compute, except where stated.
- Models: Qwen2.5-7B, Qwen2.5-Coder-14B-AWQ, Llama-3.1-8B (the three original families); Qwen3-8B (thinking off) is a replication, not a family. Qwen2.5-32B-AWQ only for the second-seed check in 3.1.
- Benchmarks: HumanEval (and MBPP where stated). Task-clustered bootstrap, 10,000 resamples, 95% CI.
- Outcome: survival of the injected false claim(s) in the final code (same detectors as v13); task pass on clean runs; true-fact cost of the cue.

## 3. Experiments and hypotheses

### 3.1 Second seeds (confirmation of v11 cue and slot results)
Qwen3-8B and Qwen2.5-32B-AWQ, frames plain / hedged / hedge_strong / hedged_suffix / assumptions slot, A1 and A3. Seed 2 only; pooled with seed 1.
- H1.1: plain minus hedged >= 5 pp with CI excluding 0 in both models.
- Position (suffix minus prefix) and slot are reported as model-dependent whatever the outcome; no pass/fail bar.

### 3.2 Self-generated labels (screen, then confirmation)
Modes (architectures): `SLH` (self-label, hedge) and `SLS` (self-label, slot). The false claim is injected into the planner's draft as before. The planner then re-reads its own draft (it sees the specification) and is told NOT to delete or change any fact, only to label the facts it is unsure about: with a hedge prefix (SLH) or by moving them, word for word, into an "Assumptions (not yet confirmed)" section (SLS). The label is therefore applied only if the model itself judges the injected claim uncertain. Survival is measured in the final code, as for every other arm. Because the model may still quietly correct a claim, the share of runs in which the claim was removed from the plan versus only labelled is reported (descriptive). Natural-error tasks (no injection, partial-view planner, as in v11 3.6) are run for the same two modes as a second check.
- H2.1 (screen): self_hedge or self_slot lowers A1 survival of the injected claim by >= 8 pp versus plain, 50 tasks, Qwen-7B (kill switch).
- H2.2 (confirmation, if H2.1 passes): pooled >= 5 pp, CI excludes 0, at least 2 of 3 original families agree; cost on true facts <= 4 pp; clean task pass not lower than plain by more than 3 pp.
- If no self-generated mode passes: leads 4b and 5 are reported as "inserted labels help; self-generation untested or failed" and the paper leans on leads 7 and the claim-count result.

### 3.3 Late-injection fixes (screen, then confirmation)
Modes (architectures, run with the late frame): `A3r` (A3 plus a supervisor prompt that treats every NOTES line as an unverified claim to check against the task) and `A3t` (A3 plus the text-level tool checks run on the NOTES text that travels with the code).
Known limit of `A3t`, found in the stub unit test: the text-level checkers flag late notes of two claim types (wrong signature, deprecated API) and do not flag the other two (package hallucination, wrong return type). A3t can therefore help at most for those two types; results are reported per claim type, and a pooled A3t effect is not claimed unless it holds in the two covered types.
- H3.1 (screen): a mode reduces late-minus-early survival under A3 by >= 8 pp on Qwen-7B and Coder-14B, 100 tasks x 1 seed.
- H3.2 (confirmation): >= 8 pp pooled over the two Qwen families, CI excludes 0, no clean-task cost above 3 pp. Llama is reported separately (v11 showed no late-injection effect on Llama).
- Descriptive: hand-read 100 supervisor misses and classify why they were missed. Descriptive only, no bar.

### 3.4 Claim-count dose
Frames `plain` (1 claim), `mc` (2 claims), `mc3` (3 claims) and `mc_slot` / `mc3_slot` (all claims placed in the assumptions slot). Claims in one plan have different types. A1 and A3, all four models, 100 tasks x 2 seeds. Survival is reported per claim (`final_survival`, `final_survival2`, `final_survival3`) and as any-claim.
- H4.1: any-claim survival increases with claim count (Jonckheere-Terpstra or a monotone trend test, p < 0.05 per model), for A1 in 4 of 4 models.
- H4.2: with all claims placed in the assumptions slot, any-claim survival is lower than plain by >= 5 pp pooled over the original families (CI excludes 0, 2 of 3 families).

### 3.5 Merge factorial
Defence: none / trailing hedge / slot / slot + trailing hedge. Attack: single early claim / late claim / two claims. Architecture: A1 / A3. 24 cells, 100 tasks x 1 seed, per model; the key cells get a second seed.
- H5.1 (additivity): slot + hedge beats the best single defence by >= 5 pp, pooled, CI excludes 0, in 2 of 3 families. If not, the cheaper single defence is reported and no merged protocol is claimed.
- H5.2 (hard attacks): at least one defence cuts survival by >= 5 pp under the late attack or the two-claim attack, 2 of 3 families.
- H5.3 (cost): clean task pass within 3 pp of plain; cue cost on true facts <= 4 pp.
- **Merge rule:** merge into a single "labelled hand-off protocol" only if the combination is not worse than the best single defence in 2 of 3 families AND H5.2 holds. Otherwise ideas are reported separately.

## 4. Decision rules
- Confirmation bar: pooled task-clustered CI excludes 0, |delta| >= 5 pp, at least 2 of 3 original families agree. Screen bar: 8 pp, single model. Qwen3-8B and Qwen-32B are replications and do not count toward the 2-of-3 rule.
- Kill switches (Monday): a new mode that fails its screen on Qwen-7B is dropped from the factorial and reported as a negative screen.
- No multiplicity correction on screens (as before); confirmations are the only claims used in the paper's main text.

## 5. Budget and schedule (projection, not measured)
- Estimate (revision 2): about 20 to 25 GPU hours for everything except the SWE-bench pilot, out of 180 h available (6 accounts x 30 h); the SWE-bench pilot is not measured (earlier guess 8 to 10 h). Calibrated on the measured v12/v13 run logs: 0.45 to 1.0 s per model call for the 7B to 14B models (Qwen2.5-7B 0.45, Qwen3-8B 0.5, Coder-14B 0.8, Llama-8B 1.0) and about 2 s for Qwen-32B; 3 calls per A1 run, 4 per self-label run, 5 per A3 run; about 2 min of setup per job. Blocks: second seeds 2.9 h (exactly the measured v12 times), factorial about 7 h (four models), claim-count dose about 2.5 h, self-labels about 2.3 h, late fixes about 1.4 h, screens and key-cell second seeds about 2.5 h, setup about 0.5 h, plus 30% margin.
- The first draft of this section said 125 to 150 h. That figure rested on one assumed run time (16 s per task-run) that the logs show to be 4 to 7 times too high (measured 2 to 5 s per run).
- With the measured rates no cuts are needed: the full design (four models, 100 tasks, second seeds on the key cells) fits in one week. Cut order if it ever runs short: SWE-bench pilot first, then the second seed on non-key cells.
- Week: Sun 18 pre-reg, code modes, smoke test, launch second seeds; Mon 19 screens; Tue 20 go/no-go and factorial part 1; Wed 21 hand-read audit, literature search and factorial part 2; Thu 22 factorial analysis and merge decision; Fri 23 confirmation seeds and optional SWE-bench pilot; Sat 24 report v5.

## 6. Exploratory or post hoc (to be labelled as such if used)
Any control added after seeing results, any hand-read categories, and any comparison not listed above. Deviations from this document are recorded in an addendum with date and reason.

## 7. Known limits carried forward
Experimenter-inserted claims; small open models; function-level benchmarks; Llama via an unverified mirror; tester shares the agents' model; novelty claims based on web search only (Google Scholar, IEEE Xplore and ACM DL still to be queried).

## 8. Revision log
- Rev 1 (2026-10-18, before any real-model run): (a) 3.2 rewritten: the first draft said the planner's labelling would be applied "after our injection point only where it labels it", which did not describe a runnable design; replaced by the self-label architectures SLH/SLS above. (b) 3.3 mode names fixed to A3r/A3t and the A3t coverage limit recorded. (c) 3.4 frame names fixed. Code: `pilots/v6/exp_t0v14.py` (built from the v13 `exp.py` by `patch_v14.py`; unit checks in `test_v14.py`; stub end-to-end run of 504 runs completed).
- Not changed: hypotheses, bars, decision rules, merge rule, budget.
- Rev 2 (2026-10-18, before any real-model run): section 5 budget replaced by the measured-rate calibration above (about 20 to 25 h instead of 125 to 150 h); cut list shortened. Code now has `T0_SEED_OFFSET` for the second-seed runs (v13 and v14 verified identical on the old frames and architectures in stub mode: 0 differences over 624 runs).
- Addendum A1 (2026-10-18, deviation, no hypothesis or bar changed): the first second-seed launch (`t0v14-s2-q3`, `t0v14-s2-q32`) ran the stale copy of `exp_t0v14.py` (md5 e57af184...) that lacked the `T0_SEED_OFFSET` line, because the file synced to the device was older than the tested one. Both jobs therefore re-ran seed 0. Found when the Qwen3-8B output matched `t0v12-4b-q3` in all 7 survival cells to the digit and the `seed` column read 0. Not used as seed-1 evidence. By-product: the pipeline reproduces exactly under the same seed (A1 and A3, Qwen3-8B). Corrected jobs `t0v14b-s2-q3` and `t0v14b-s2-q32` embed md5 27e010f6... (offset line confirmed in the embedded source, offset=1 in both run settings). Rule from now on: before any seed-1 number is reported, the `seed` column must equal 1 and the results must differ from the seed-0 run.
