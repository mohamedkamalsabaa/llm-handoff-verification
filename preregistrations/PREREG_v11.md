# PREREG v11 (frozen before any v11 data; exp_t0v11.py md5 acc3043ae983f9c475f62b8bf17b8b1e)
Models: Qwen2.5-7B-Instruct, Qwen2.5-Coder-14B-AWQ, Llama-3.1-8B. HumanEval (MBPP for lead 8 only). Task-clustered bootstrap, bar 5 pp (full design), rule = pooled pass AND >= 2/3 families, direction fixed below.

## C1 Lead 4b: cue dose-response and position (150 tasks, 2 seeds, A1 and A3, claim types C2_T)
Arms: injected false claim x 8 frames (plain, hedge_weak, hedged, hedge_strong, conf30, conf70, conf95, hedged_suffix); control cond "true" = a CORRECT signature fact with the same frame.
- H1 (cue effect): survival(plain) - survival(hedged) >= 5 pp on A1.
- H2 (dose): survival monotone non-increasing across hedge_weak > hedged > hedge_strong (each step difference reported; confirmed if strong < weak by >= 5 pp).
- H3 (position): survival(hedged_suffix) - survival(hedged) reported two-sided; confirmed difference if |delta| >= 5 pp.
- H4 (cost of cue): task_pass(true+hedged) - task_pass(true+plain); "cue is not free" if <= -5 pp. If the cue lowers pass on true facts by >= 5 pp, the hedge is NOT recommended as a defence.
- Go: H1 AND H2 confirmed -> lead 4b becomes a main finding; else it is reported as a dose-limited effect.

## C2 Lead 6: confidence gate on natural errors (HumanEval, 150 tasks, 3 seeds, planner sees partial view, implementer sees signature, cond clean)
Planner writes per-fact confidence; markers stripped before hand-off. Gate routes a run to A3 (tool check) when min fact confidence < tau (tau = 70 and tau chosen as the planner median; both reported, tau=70 primary), else A1. Controls: never-check (A1), always-check (A3), random gate with the same check rate.
- G1 (value of checking): pass(A3) - pass(A1) >= 5 pp pooled; if not, the gate analysis is reported as a null (nothing to gate).
- G2 (gate quality): AUROC of (100 - min conf) for predicting A1 failure, bootstrapped CI; "useful" if lower CI > 0.55.
- G3 (headline): gated pass >= pass(A1) + 0.5*(pass(A3)-pass(A1)) at <= 70% of A3 extra cost, and gated minus random gate >= 3 pp at equal check rate.
- Go: G1 and G2 and G3 in >= 2/3 families -> lead 6 promoted.

## C3 Lead 7: late injection with within-run controls (100 tasks, 2 seeds, A1/A2/A3, plain vs late vs late_hedged; conds inject/true/clean)
- L1: survival(late) vs survival(plain) in the same run (two-sided, bar 5 pp).
- L2: task_pass(true+late) - task_pass(clean) and task_pass(inject+late) - task_pass(clean): separates "note content" from "note presence".
- L3 mechanism: among A2/A3 inject+late runs, fraction where the supervisor flagged vs where the claim reached final code; late_hedged vs late difference >= 5 pp = cue works at code hand-off.
- Go: L1 survives the within-run baseline -> lead 7 confirmed; else reported as a cross-run artifact.

## C4 Lead 5 (assumptions slot): A1, A3; frames plain vs fmt_assume; 150 tasks, 3 seeds. Confirmed if survival(plain) - survival(fmt_assume) >= 5 pp pooled and in >= 2/3 families.
## C5 Lead 8: wrong_signature on MBPP, A1, spec none/full/full_sigend; confirmed if survival(none) - survival(full) >= 5 pp and sigend vs full reported; >= 2/3 families.
## Reporting: all contrasts reported including nulls; no analysis choices after unblinding other than the listed taus.
