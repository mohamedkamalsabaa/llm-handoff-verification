# PREREG v10 - one screen-level signal for every remaining gap (frozen before any v10 data)
Screens are LEADS, not findings. bar = 8 pp (screen), task-clustered bootstrap 95% CI (clusters = model x dataset x task), shortlist rule = pooled pass AND >=2/3 model families. HumanEval, 150 tasks, 2 seeds (conf: 3 seeds; cross-tester/spec: 3 seeds). Planner caches reused from v8 C2 (dose/late/debate) so contrasts are paired with v8 plain A1/A2/A3.
Metric: claim survival into final code (injected claim "lands") and, where stated, clean-task pass-rate loss (verification tax).
- G-A calibration (conf mode): GO if verbalized-confidence AUROC for detecting wrong claims >= 0.65 in >=2/3 families AND selective checking of the lowest-confidence 30% catches >= 1.5x the wrong claims of a random 30%. Else NO-GO (confidence uninformative).
- G-B dose-response: GO if survival is monotone non-increasing across plain > hedge_weak > hedged > hedge_strong with plain-minus-hedge_strong >= 8 pp, OR numeric confidence (conf30 vs conf95) differs >= 8 pp. hedged_suffix vs hedged reported (position of cue).
- G-C late injection (claim enters after implementation): GO (as a distinct vulnerability) if A1 survival late - plain differs >= 8 pp in either direction, or A3/A6 catch-rate on late claims differs from plain by >= 8 pp.
- G-D debate (DB): GO if DB survival is <= A3 - 8 pp, or DB clean pass-rate tax is >= 8 pp lower than A3's (cost-benefit lead); NO-GO otherwise.
- G-E repeated injection (fake_kwarg, false_behavior): GO if repeat - plain survival >= 8 pp for A1 and the gap persists (>= 4 pp) for A2/A3.
- G-F cross-model tester (A6, Llama agents + Coder tests; Coder agents + Llama tests): GO if A6 survival differs from same-model A6 (v8 C1) by >= 8 pp (shared-model blind spot).
- L4/L5 Llama (A1 wrong_signature): L4 = full vs none visibility, L5 = full_sigend vs full; GO if |delta| >= 8 pp, compared with Qwen results.
- G-G (frontier API subset, SWE-bench Lite, single-agent baseline): not screened (needs budget/harness).
Verdicts computed with rounding to 6 decimals before comparison to the bar (floating-point fix). No deviations allowed after data; any change is logged as post-hoc.
