# Preregistrations

Each wave was planned in a document written and frozen before its data were collected: hypotheses, task selection, the decision rule (task-clustered bootstrap 95% CI excluding 0 and |difference| >= 5 percentage points), stop rules and deviations. Results sections and deviation logs were added below the frozen part after the runs, and are marked as such. The documents were not deposited in a public registry.

Git commit dates do not show when a document was written. The freeze date is stated at the top of each document; any later archive deposit can establish the release date only.

For this release, Kaggle account names were replaced by `acct1` to `acct8` and a few internal working notes were removed. No hypothesis, design, rule or result was changed.

| File | Wave | Frozen |
|---|---|---|
| PREREG_v5.md | First confirmation wave | 1 Oct 2026 |
| PREREG_v6.md | Third model family, more claim types | 11 Oct 2026 |
| PREREG_v7_screens.md | Screens: claim wording, execution check | 12 Oct 2026 |
| PREREG_v8.md | Confirmation: independent tester (A6), hedged wording | 12 Oct 2026 |
| PREREG_v9.md | Screens: relay depth, hand-off format | 12 Oct 2026 |
| PREREG_v10.md | Screens for the remaining gaps | 14 Oct 2026 |
| PREREG_v11.md | Cue dose and position, confidence gate, late injection | 14 Oct 2026 |
| PREREG_v13.md | Parallel implementers, two claims at once | 16 Oct 2026 |
| PREREG_v14.md | Self-labels, late-injection fixes, claim count, merge factorial | 18 Oct 2026 |
| PREREG_v15.md | Self-label controls, A3t, merge factorial | 21 Oct 2026 |
| PREREG_v19.md | Second seeds, true-fact cost, Qwen3-8B, BigCodeBench-Hard defences | 25 Oct 2026 |
| PREREG_v20.md | Qwen3-32B | 25 Oct 2026 |
| PREREG_v21.md | Four GGUF models on llama.cpp | 26 Oct 2026 |
| PREREG_v22.md | Second seed of v21 | 30 Oct 2026 |
| PREREG_v23.md | Check after the reviewer | 31 Oct 2026 |
| PREREG_kits.md | Reviewer follow-ups: ClassEval, SWE-bench, API drift, natural errors | 31 Oct 2026 |
| PREREG_v24.md | New tasks to enlarge the samples (blocks A, B, C, F) | 17 Nov 2026 (addendum C 18 Nov) |
| PREREG_v24_D5.md | Deviation D5: MBPP wrong-return-type rerun | 26 Nov 2026 |
| PREREG_v25.md | SWE-bench extension, ClassEval clean runs | 26 Nov 2026 |
| PREREG_v26.md | Environment check on the new Kaggle image | 27 Nov 2026 |
| PREREG_v27.md | SWE-bench second seed, BigCodeBench-Hard extension | 27 Nov 2026 |
| PREREG_v29.md | Specification visible to the workers; spec-aware peer control (A1s) | 6 Dec 2026 |

There is no separate document for v12 (it reran the v11 cue design on Qwen3-8B and Qwen2.5-32B), v16 and v17 (the balanced design and its scale check, which use the decision rules of the earlier documents), or v18 (BigCodeBench-Hard, task list frozen before any model run; see `code/harness/bcb_prepare.py`).
