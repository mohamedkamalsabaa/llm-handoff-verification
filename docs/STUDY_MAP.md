# From study records to the manuscript

Page numbers refer to the supplied PDF (4). The mapping follows the study populations and measurements. Earlier filenames such as `T1_tokens_per_claim.csv` use older numbering.

## Operational definitions

A1 passes the plan to peers without an explicit check. A2 uses an LLM supervisor. A3 adds deterministic tools to supervision. A4 uses self-review. The independent tester called A5 in the paper is **A6** in the relevant logs. Historical A5 denotes a different intervention. “Removed API” maps to `deprecated_api`. The short labels q7, c14 and l8 identify Qwen2.5-7B, Qwen2.5-Coder-14B and Llama-3.1-8B.

A run belongs to a job and a cell. Use the full within-cohort scientific key in `reproduce/common.py`, with block, condition or frame where required. Use job, cell and run to join the hop logs. The primary survival indicator is the union of present and mutated. For Table 14 the indicator is an actual import. A failed probe and a missing detector field have different meanings. Task pass is a separate outcome. The first MBPP example can also be scored, so an assertion that every scored example was hidden would be inaccurate.

## Main evidence ledger

| Exhibit | Page | Fields | Source and estimator |
|---|---:|---:|---|
| Table 2 | 12 | 7 | Mean claim lengths from archived token measurements. No retokenization. |
| Table 3 | 16 | 84 | v16. Final survival across 7 claim types, 3 deployments and 4 configurations. Each cell contains 450 runs. |
| Table 4 | 18 | 63 | v16. Aggregate seeds within model–task pair, then compute A1, A2 and A4 minus A3. Each paired bootstrap uses 2,000 draws with seed 0. |
| Table 5 | 19 | 98 | v16 and v24 block A. Rebuild the contrast table with the released block A script. The planned comparison uses 3,000 draws with seed 24. |
| Table 6 | 21 | 21 | Clean pass comes from the matched earlier waves. Mean tokens, estimated compute and survival come from v16. |
| Table 7 | 22 | 18 | v29, seed 0. Compare hidden and full specification blocks. Preserve the order of bootstrap calls with seed 29. |
| Table 8 | 24 | 105 | v16 hop records. A1 lacks a supervisor check. The absent stage is omitted. |
| Table 9 | 25 | 12 | v11 timing comparison. Compute plan-stage minus late-note survival by deployment and pooled. |
| Table 10 | 27 | 108 | v15f and v19–v22 factorial waves. The multiple-claim outcome is the union within a program. Qwen3-32B contributes one seed. |
| Table 11 | 28 | 75 | v18 BigCodeBench-Hard, 79 tasks, 9,480 injected runs. Four survival rates and the A1 minus A3 contrast per model and claim. |
| Table 12 | 29 | 60 | ClassEval, 79 tasks. Use 8,532 injected observations for survival and retain 2,844 clean observations separately. |
| Table 13 | 29 | 27 | SWE-bench Verified, 129 issues from 11 repositories. Use the corrected first wave and both subsequent seed cohorts. Include edit-rate ranges. |
| Table 14 | 30 | 12 | Package kit. 128 tasks, 160 model–task pairs and 3 seeds. Estimate import rates separately for natural and templated names. |

The ledger includes intervals in Tables 4, 5 and 7. Additional intervals for Tables 9 and 11–14 are in `reference/intervals.csv`. Other descriptive text, literature comparisons in Table 1, boldface, captions and significance typography are outside the field count.

## Figures and checks beyond the tables

- Figure 2 on page 17 uses v14s. The 24 percentage labels represent at least one surviving claim and task pass for four conditions and three deployments.
- Figure 3 on page 22 uses a three-claim subset of v16. Each point summarizes 1,350 runs. The extraction recovers 12 pairs of token and survival coordinates from vector markers. The check is tied to this PDF layout.
- `reference/earlier_tasks.csv` contains 145 additional task IDs seen in earlier injection studies. All 376 additional tasks are disjoint from the 150 primary tasks.
- `reference/replication.csv` separates support in at least two deployments from the stricter pooled-baseline rule. The main decision rule combines an absolute effect of at least five percentage points with a confidence interval excluding zero.
- `reference/signature_trace.csv` counts 41 reappearances in 114 restored signatures. It records an output sequence and does not identify reviewer intent.
- `reference/conditional_edits.csv` restricts the Llama comparison to issues edited by both arms. The subset depends on observed behavior. These estimates describe edit pairs and do not estimate resolution of repository issues.
- `reference/environment.csv` pairs 5,760 observations by model, claim, seed, architecture and task. This provides a restricted comparison of two recorded environments.

## How the modules fit together

1. `reproduce/paper.py` keeps PDF extraction separate from estimation and rejects a changed PDF digest.
2. `reproduce/replay.py` verifies eight notebook payloads, stages the recorded tables in temporary storage and compares three historical readouts. `reproduce/extended.py` adds supplementary programs.
3. `reproduce/common.py` checks model labels, token arithmetic, duplicate keys and detector categories. `reproduce/measure.py` implements matched pass comparisons and binary and three-category human agreement.
4. `reproduce/tables.py` builds the ledger. `reproduce/robustness.py` supplies alternative measurements and figure inputs. `reproduce/intervals.py` compares follow-up endpoints and supplies a declared reanalysis.
5. `reproduce/integrity.py` verifies the distribution and original member hashes, including incomplete MBPP attempts. Run it before interpreting an analysis from a transferred copy.

## Historical execution environment

The authors describe Kaggle sessions using two Tesla T4 GPUs. The original job definitions distinguish vLLM and llama.cpp deployments. The main runs used temperature 0.7, top-p 0.9 and a context length of 8,192 tokens. Main Qwen and Llama generation caps were 768 and 1,536 tokens respectively. Sampling used seed 2026. Consult the version-specific builders for exceptions and the deviation log for image and parser changes. These are reported settings. Local checks do not establish historical hardware state, weight identity or service behavior.

The archive contains neither complete raw generation caches nor every external benchmark fixture. Use the original code within the provenance archive when examining byte-sensitive patch sequences. Run only the offline commands in the root guide for reviewing the released measurements.
