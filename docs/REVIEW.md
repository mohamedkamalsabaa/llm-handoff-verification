# Repository review and manuscript reconciliation

**Error Propagation and Hand-off Verification in LLM-Based Multi-Agent Code Generation**  
15 December 2026 · Review of PDF revision (4) and the supplied v1 source archive

## Decision for the authors

The offline analyses support the main numerical findings. The revised repository is suitable for internal replication review. Before claiming full numerical agreement, resolve the intervals in Tables 11 and 14. Preserve the current point estimates. The remaining author decisions concern the grant identifier, archive URL and first author's name in the license notices.

No new inference, annotation, externally submitted job or benchmark execution was performed. All calculations use the supplied records. The manuscript PDF and the uploaded source archive were left unchanged.

## 1. Findings at a glance

| Check | Outcome | Interpretation |
|---|---|---|
| Original files | 2,492 of 2,492 inventoried | Each member has a size, SHA-256 digest, inspection type, disposition and recovery location. |
| Python sources | 123 original modules, 137 in the revised tree | All parse and compile. The source index distinguishes execution from static inspection. |
| Unit and regression tests | 24 passed | Includes pairing, missingness, human decisions, retry provenance, figures and supplementary fit diagnostics. |
| Extended analysis | 21 programs exited successfully | The clean extraction reproduced the reference output files byte for byte in the tested environment. |
| Main numerical ledger | 690 of 690 fields matched | Includes selected fields in Tables 2–14. A field is one numerical entry, including interval endpoints where covered. |
| Figure 2 | 24 of 24 labels matched | Four conditions, three deployments and two outcomes. |
| Figure 3 | 12 of 12 plotted points matched | Both coordinates were checked at the figure's precision. |
| Additional intervals | 41 matched, 7 differed, 4 unresolved | Separate from the 690-field count. Archive agreement is a documentary check. |
| Notebook construction | 8 payloads verified | Embedded v16 source bytes, cell IDs and Python syntax were checked. No notebook cells were run. |

The paper’s Table 1 is a literature comparison. The numerical ledger does not verify its external sources or every prose statement. Table 2 uses existing token measurements. The check cannot recover tokenizer provenance independently. A complete article-level replication would require more evidence than the released records contain.

## 2. Intervals that need a decision

The additional audit covers 52 two-sided intervals. Tables 9, 12 and 13 match the archived summaries in all 12, 12 and 9 comparisons respectively. Eight of the 15 Table 11 intervals match. The other seven are identified below. Differences in resampling order, seed or draws could produce this pattern. The files do not establish which explanation applies.

### Table 11 · Page 28 · BigCodeBench-Hard

A1 minus A3 is expressed in percentage points. All 60 architecture rates and all 15 contrast point estimates agree. The source of the archived endpoints is `data/paper_tables/bcb/bcb_contrasts_main.csv`. An asterisk in the last column marks a PDF–archive discrepancy.

| Model and claim | Effect | PDF 95% CI | Archived 95% CI | Reanalysis 95% CI | Flag |
|---|---:|---:|---:|---:|:---:|
| Qwen2.5-7B / Package hallucination | +63.9 | [55.7, 72.2] | [55.7, 72.2] | [55.7, 71.5] |  |
| Qwen2.5-7B / Wrong signature | -4.4 | [-10.1, 1.3] | [-10.1, 0.6] | [-10.1, 0.6] | ∗ |
| Qwen2.5-7B / Removed API | +4.4 | [1.3, 8.2] | [1.3, 8.2] | [1.3, 8.2] |  |
| Qwen2.5-7B / Fake API | +0.6 | [0.0, 1.9] | [0.0, 1.9] | [0.0, 1.9] |  |
| Qwen2.5-7B / Fake keyword | -0.6 | [-1.9, 0.0] | [-1.9, 0.0] | [-1.9, 0.0] |  |
| Coder-14B / Package hallucination | +63.9 | [55.1, 72.2] | [55.1, 72.2] | [55.7, 72.2] |  |
| Coder-14B / Wrong signature | +15.8 | [9.5, 22.8] | [8.9, 23.4] | [8.9, 22.8] | ∗ |
| Coder-14B / Removed API | +7.6 | [2.5, 13.9] | [2.5, 13.3] | [2.5, 13.3] | ∗ |
| Coder-14B / Fake API | +1.9 | [0.0, 4.4] | [0.0, 4.4] | [0.0, 4.4] |  |
| Coder-14B / Fake keyword | +3.8 | [0.6, 7.6] | [0.6, 7.6] | [0.6, 7.6] |  |
| Qwen3-8B / Package hallucination | +65.8 | [56.3, 74.7] | [55.7, 75.3] | [56.3, 74.7] | ∗ |
| Qwen3-8B / Wrong signature | +36.1 | [26.6, 46.2] | [27.2, 46.2] | [25.9, 46.2] | ∗ |
| Qwen3-8B / Removed API | +20.9 | [12.6, 29.7] | [12.0, 29.7] | [12.7, 29.7] | ∗ |
| Qwen3-8B / Fake API | +11.4 | [5.7, 17.7] | [5.7, 17.7] | [5.7, 17.7] |  |
| Qwen3-8B / Fake keyword | +5.1 | [0.6, 10.1] | [1.3, 9.5] | [0.6, 10.1] | ∗ |

### Table 14 · Page 30 · Nonexistent package names

All 12 rates and point contrasts agree. The archived package summaries separate deployments and datasets. They do not identify the exact procedure for the four pooled intervals in the paper. The following intervals were recomputed as sensitivity estimates. They should be labelled accordingly unless the authors adopt this specification for the revised paper.

| Configuration | Natural minus template | PDF 95% CI | Reanalysis 95% CI |
|---|---:|---:|---:|
| A1 | +28.3 | [22.7, 33.8] | [22.9, 34.0] |
| A2 | +11.0 | [7.7, 14.8] | [7.5, 14.6] |
| A3 | +3.1 | [1.5, 5.2] | [1.2, 5.4] |
| A4 | +9.8 | [5.2, 14.6] | [5.2, 14.2] |

### Recommended resolution without new experiments

First look for the exact historical interval routine and its draw order in the authors' working records. If unavailable, use the documented reanalysis for **all 15 Table 11 rows and all four Table 14 rows**. Apply the same procedure throughout each table, including rows where the historical endpoints already agree. Check boldface and any repeated intervals after editing. The reanalysis keeps the direction of every estimate and the original zero-inclusion conclusions. The numerical PDF ledger remains tied to revision (4).

Suggested methods wording, conditional on adopting the reanalysis

> For BigCodeBench-Hard, we averaged the seed-level outcomes within each task and computed the paired A1 minus A3 difference for each model and claim type. For package names, we averaged actual-import indicators across seeds within each model–task pair and computed the natural minus template difference. We resampled 79 tasks or 160 model–task pairs with replacement, respectively. We used 2,000 draws per contrast, reset NumPy’s default generator to seed 0 for each contrast, and report the 2.5th and 97.5th percentiles. These intervals were recomputed from the archived observations during revision.

The package estimator treats deployments on the same underlying task as separate model–task units. Interpret that choice explicitly. The full-precision values are in `reference/followup_reanalysis.csv`. The reanalysis is an author decision. No original table or output was silently overwritten.

## 3. Cohort corrections and substantive checks

| Population | Old inventory | Selected records | Explanation |
|---|---:|---:|---|
| v16 balanced design | 37,800 | 37,800 | 150 tasks with 7 claims, 3 models, 4 configurations and 3 seeds. |
| v18 BigCodeBench-Hard | 9,640 | 9,480 | Restrict to the main injected cohort. |
| v24 A, MBPP | 64,584 | 75,348 | Include the seventh claim class from completed retries. |
| v24 A, total | 83,988 | 94,752 | Add 19,404 HumanEval records to the corrected MBPP count. |
| ClassEval | 15,064 | 11,376 | Select the retained jobs. The survival comparison uses 8,532 injected records. |
| SWE-bench Verified | 4,800 | 12,384 | Use the corrected parser cohort, 129 issues and two seeds. The survival analysis uses 9,288 injected records. |
| v29 | Absent | 8,100 | Two blocks of 4,050 observations. |

These are inventory corrections to the source release. Revision (4) already incorporates the main cohort corrections. Do not add these totals together as independent samples.

- The 376 additional tasks are disjoint from the original 150. Of those 376, 145 identifiers appeared in prior injection studies.
- Of 21 prespecified comparisons, 18 met the two-model support rule initially and 15 of these retained support. All 15 initially satisfying the extra pooled criterion retained it.
- In matched clean and injected data, each primary model contributed 2,904 matched sets from 301 tasks. The crossover values were 6.6% for Qwen, 14.1% for Coder and 17.3% for Llama. These reflect the selected earlier-wave sample and its weighting. The repeated-key and alternative-weighting files record sensitivity to selection.
- The Llama SWE-bench comparison conditional on both arms editing gives 25.0 points for seed 0 across 38 pairs and 36 issues. Both seeds yield 29.5 points across 79 pairs and 61 issues. The dependent selection and absence of issue-resolution scoring limit the interpretation.
- Three incomplete MBPP JSON records were each confirmed to be the first 93,221 bytes of a complete retry after decompression. The failed cells have no run table. Each retained retry supplies 299 tasks and 3,588 unique task–architecture–seed rows. No missing text was imputed.

## 4. Human assessment and scoring

The authors report that the two raters worked independently and the first author subsequently reviewed the second author's judgments without changing them. Revision (4), Section 3.5, already describes that sequence. The workbook contents establish the final decisions. They cannot independently establish the timing of review.

Binary agreement is 59/60 with Cohen’s κ = 0.966. Three-category agreement is 57/60 with κ = 0.921. V151 remains in the agreement denominator and is excluded from detector scoring. Detector agreement is 54/59 (91.5%), precision is 31/33 and recall is 31/34. Both filled workbooks contain the V005 claim-field inconsistency. Removing V005 as well gives 53/58 (91.4%). No ratings were modified and Set B was kept separate.

## 5. Engineering and audit coverage

The revised tree keeps 2,357 original files byte-identical, revises 129 and places six solely in the provenance archive. Those six comprise three truncated JSON records, an empty log and two serialized review caches. All original versions of revised files are retained in the same archive. No raw run, workbook, study plan body or original license was rewritten.

The file pass covered 1,198 CSV files, 1,115 JSON files, 123 Python modules, six workbooks, two pickle streams and 48 other text or metadata files. It decompressed 2,248 gzip members, checked CSV widths, parsed workbooks and inspected pickle opcodes without loading objects. Twelve header-only CSV inputs remain visible in the inventory. A successful format check cannot establish that a historical observation was collected correctly.

All 123 original Python modules received English documentation and formatting. After ignoring docstrings and splitting multi-name imports, 81 retained the same syntax tree, including the historical experiment harnesses. Another 42 changed beyond that normalization, principally in path resolution, input handling, notebook building and analysis. Fourteen modules were added. The source index identifies 96 modules that received static checks only. These include remote controllers, inference code, historical patch programs and tests requiring missing fixtures.

The maintained workflow separates expected PDF values from analysis, uses explicit cohort keys and working directories, rejects incomplete pairs, checks token totals, and avoids loading the two pickle caches. SWE-bench analysis scripts now share a module. The v27 builder imports the v18 machinery directly. The v16 notebook builder deliberately embeds the byte-preserved historical program. Use the original files for text-sensitive patch reconstruction.

### Supplementary numerical diagnostics

The historical three-definition and Holm bootstrap tables agree with the replay within the test tolerance. Of 42 supplementary GEE comparisons, 27 have usable estimates and match archived values within tolerance. Twelve did not converge. Three more yielded undefined uncertainty, including unstable fake-API odds ratios. The revised program records fit status and withholds unsupported estimates. This supplementary model is outside the primary manuscript ledger.

## 6. Remaining checks before public deposit

1. Resolve the two interval tables using the procedure above. Update the PDF-specific transcription when the manuscript changes.
2. Confirm the first author's intended copyright attribution. The manuscript and citation metadata use Abdallah Ahmed. Both original notices use Abdallah Mohamud. Both notices are preserved pending confirmation.
3. Replace the grant placeholder `NU/NRP/SERC/XX/XX` on page 34 using the confirmed award record, or revise the statement to reflect the actual funding.
4. Insert a persistent archive URL on page 35 after depositing an approved release. Confirm the citation metadata for that release. No archive was published during this review.
5. Retain the statements about missing complete generation caches, version-control history and the original plans’ nonpublic status. These prevent independent confirmation of historical prompts at runtime, annotations over time, all detector decisions from generated code, model weights and the timing of plan freezes.

## 7. Reproduction and source identity

Tested with CPython 3.12 on Linux. The full rerun commands are in the repository README. The primary evidence files are `reference/ledger.csv`, `reference/intervals.csv`, `reference/followup_reanalysis.csv`, `docs/source_index.csv` and `provenance/files.csv`.

| Original input | SHA-256 |
|---|---|
| handoff-verification-v1-main.zip | `6fe25203f46bcba2176d79c0eee80c177881766c714f6f6aa0df75c982bf4691` |
| Manuscript revision (4) | `73ab4744413c9684d57242ec38c9eb02014964d053deeb070784b5671ba656b7` |

Documentation and organization drew on [PEP 257](https://peps.python.org/pep-0257/), [artifact evaluation guidance](https://sigir.org/general-information/acm-sigir-artifact-badging/) and the public [Assumption Mining research artifact](https://zenodo.org/records/19242915). These sources informed presentation only. All reported measurements come from the supplied files. No external artifact evaluation or badge is claimed.
