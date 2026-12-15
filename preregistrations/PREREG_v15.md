# Pre-registration v15: self-label controls, A3t confirmation, merge factorial, frontier lead

Date written: 2026-10-21 (before any v15 run). Follows `prereg-v14-labelled-handoff-factorial.md` and `v14-screens-results-2026-10-21.md`. Code: `pilots/v6/exp_t0v15.py` (md5 019bf23f..., built from the verified v14 code by `patch_v15.py`; stub tests passed), `exp_t0v15g.py` (Gemini backend, md5 f1098c3d...).

## 0. Why v15 (finding from the v14 screens that changes the framing)
In the SLH/SLS screens the planner was told to change no fact and only mark the unsure ones, but it removed the injected claim from the plan in 31-69% of runs (SLH: Qwen-7B 69/100, Coder-14B 37/100, Llama 36/100; SLS: 43, 54, 36). Final survival among claims that stayed in the plan (labelled or not) was close to the unlabelled A1 value (SLH 52/68/48% vs A1 49/60/58%; SLS 56/59/61%); among removed claims it was about 0-11%. So the screen drop is mostly deletion by the second planner pass, not an effect of the label. The conditional comparison is biased (the planner keeps the claims it believes), so it is not evidence either way about labels; a matched control is required.

## 1. Experiments and hypotheses
### 1.1 Self-label controls (J1; HumanEval + MBPP, 150 tasks, 2 seeds, 3 families, A1 pipeline)
Arms: A1 (no extra pass); SLC (same extra planner pass, told to change nothing and mark nothing); SLR (self-review pass allowed to correct or delete unsure facts); SLH (hedge prefix labels); SLS (assumptions-slot labels).
- H1.1 (second look): SLR minus A1 survival <= -5 pp, pooled CI excludes 0, 2 of 3 families.
- H1.2 (labels beyond the extra pass): SLH or SLS survival at least 5 pp below SLC, pooled CI excludes 0, 2 of 3 families. If neither holds, "self-labelling" is reported as "a second planner look", not as a labelling effect.
- H1.3 (cost): task pass of SLH/SLS/SLR not lower than A1 by more than 3 pp on clean runs (clean control not run in J1; reported as pass under injection only, flagged).
- Descriptive: share of claims removed at the extra pass per arm; survival conditional on retention.

### 1.2 A3t confirmation (J2; HumanEval, 150 tasks, 2 seeds, 3 families, A3 vs A3t, frames plain and late)
- H2.1: late survival A3 minus A3t >= 8 pp pooled over the two Qwen families, CI excludes 0 (as H3.2 in v14). Llama reported separately (no late gap expected). Known limit: the notes tool check covers only wrong_signature and deprecated_api claims.
- A3r was dropped at the v14 screen (Qwen-7B +3 pp).

### 1.3 Merge factorial (Thursday; HumanEval, 100 tasks, 1 seed, 3 families; second seed on decisive cells Friday)
Defence x attack, supervisor A1 and A3t:
- single claim: plain | hedged_suffix | fmt_assume | fmt_assume_hs (slot + trailing hedge)
- late claim: late | late_hs | late_slot | late_slot_hs
- two claims: mc | mc_hs | mc_slot | mc_slot_hs
Rules unchanged from v14: merge only if the combination is not worse than the best single defence in 2 of 3 families AND one defence cuts survival >= 5 pp under the late or two-claim attack (2 of 3 families). Otherwise defences are reported separately. Self-label arms enter only if H1.2 holds.

### 1.4 SWE-bench Lite pilot (Friday; about 50 tasks; Coder-14B and Qwen-32B; none vs the best defence)
Descriptive; no bar. Skipped if J1-J2 or the factorial overrun.

### 1.5 Frontier lead (free API; 50 HumanEval tasks, 1 seed)
Gemini free API (best available flash model, logged), CPU Kaggle notebook, key via Kaggle Secret. Arms: A1 plain / hedged_suffix / hedge_strong; SLH plain. Descriptive lead only, no bar: does the hedge effect and the deletion behaviour appear in a much stronger model. Free-tier rate limits apply (6 requests/minute used); a daily-quota stop ends the run and is reported.

## 2. Decision rules
Confirmation bar: pooled task-clustered bootstrap CI excludes 0, |delta| >= 5 pp, at least 2 of 3 original families agree. Screen bar 8 pp, one model. Qwen3-8B, Qwen-32B and Gemini are replications or leads and do not count toward the 2-of-3 rule.

## 3. Budget
J1 about 7 GPU hours, J2 about 4 hours (estimated from measured throughput). Factorial about 12 hours. Total well under the 4-account allowance.

## 4. Deviations log
- 2026-10-21: acct2 refused pushes ("maximum batch GPU session count of 2 reached") although all its notebooks showed COMPLETE; the two Coder-14B v15 notebooks were run on acct3 and acct4 instead.
- 2026-10-21 (after J1 and J2, before the factorial): (a) H1.2 failed (labels add nothing beyond a neutral re-read, pooled +1.3 and +0.3 pp), so SLH/SLS do not enter the factorial. (b) POST HOC, declared: the self-review arm SLR (H1.1 passed, 35-53 pp) is added to the factorial as a defence, with a clean-task cost control (A1, A3t, SLR, plain frame, clean condition, 150 tasks x 2 seeds) and SLR vs A3t compared in the same runs. (c) H2.1 (A3t, 8 pp bar) was not met (+6.0 pp pooled over the Qwen families); A3t is kept as a modest partial fix. (d) Factorial layout: per model, F1 = single-claim and two-claim frames (plain, hedged_suffix, fmt_assume, fmt_assume_hs, mc, mc_hs, mc_slot, mc_slot_hs) with archs A1, A3t, SLR; F2 = late frames (late, late_hs, late_slot, late_slot_hs) with archs A1, A3t, SLR plus the clean-cost run; 100 tasks, 1 seed; accounts acct1 (Qwen-7B), acct3 (Coder-14B), acct4 (Llama-8B).
