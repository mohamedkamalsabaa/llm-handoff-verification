# Error Propagation and Hand-off Verification in LLM-Based Multi-Agent Code Generation

Replication materials for the manuscript by Abdallah Ahmed, Mohamed Sabaa and Abdullah Khanfor. This edition is tied to the supplied 39-page PDF, revision (4). The analysis uses recorded observations and runs on a CPU. It makes no model requests.

**Read the [verification report](docs/REVIEW.md) before citing the results.** The primary ledger matches 690 selected fields. A separate comparison identifies seven confidence intervals in Table 11 that differ from the archived summary. The exact pooled interval procedure for Table 14 remains unresolved.

## Reproduce the checks

Use CPython 3.12 in the project root. The release was tested on Linux. Installation requires access to the listed packages. Analysis after installation is local.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m reproduce.integrity
python -m unittest discover -s tests -v
python -m reproduce --out audit_output
```

Select a fresh output directory on each run. Start with `ledger.csv` for the values in the manuscript, `intervals.csv` for the additional interval audit and `followup_reanalysis.csv` for the explicitly declared alternative estimates. Inspect `agreement.csv` and `validation.csv` together to distinguish annotator agreement from detector performance.

### Supplementary analyses

The following command runs the core audit and 21 historical analysis programs, including the review analyses. Temporary staging expands the relevant compressed run files and rebuilds the review cohorts. See `extended/status.csv` for exit codes and output sizes.

```bash
python -m pip install -r requirements-extended.txt
python -m reproduce --extended --out audit_extended
```

### Check the manuscript transcription

The manuscript is supplied separately. Install Poppler with `pdftotext` on the executable search path, then run the commands below with the local PDF path. The extraction checks its SHA-256 digest before interpreting the table layout and chart geometry. A different revision needs a separate extraction review.

```bash
python -m pip install -r requirements-pdf.txt
python -m reproduce.paper "/path/to/manuscript.pdf"
```

## Repository guide

| Location | Purpose |
|---|---|
| [Study map](docs/STUDY_MAP.md) | Page numbers, denominators, study waves, exclusions and estimators |
| [Source index](docs/source_index.csv) | Module purpose, compilation, runtime coverage and comparison with original syntax |
| [File inventory](provenance/files.csv) | File-level examination, byte sizes and checksums for all 2,492 original members |
| [Analysis](reproduce/) | Supported offline entry points, checks and data transformations |
| [Tests](tests/) | Portable numerical, provenance and cohort regression tests |
| [PDF transcription](manuscript/exhibits.json) | Expected printed values, independent of the computed estimates |
| [Reference outputs](reference/) | Outputs from the tested offline workflow, including supplementary readouts |
| [Run records](data/runs/) | Compressed logs from historical tasks and follow-ups |
| [Original summaries](data/paper_tables/) | Historical table names predate the current paper numbering |
| [Validation](data/detector_validation/) | Anonymous item IDs, original rating sheets, detector keys and scoring entry point |
| [Historical programs](code/) | Documented harnesses, job builders, controllers, analyses and fixture-dependent tests |
| [Study plans](preregistrations/README.md) and [deviations](DEVIATIONS.md) | Author-supplied plans and departures from the planned procedures |

## Scope and preservation

The primary analysis reads stored scores, token counts and hop records. Missing generation caches limit independent reassessment of program text. Tests compile eight v16 notebook payloads and verify their embedded historical source without running notebook cells. Job controllers may submit work, and inference harnesses may execute generated code. Keep those workflows separate from the analysis. Historical text patchers depend on the unformatted inputs.

The original bytes of every revised or quarantined file are kept at the same relative path inside `provenance/originals.zip`. Unchanged inputs are stored once in the working tree. Do not deserialize the archived pickle files. The review workflow builds compressed CSV files directly from logs. The included checksums establish internal consistency. They do not establish authorship, collection dates or preregistration.

## Citation and licenses

Use [CITATION.cff](CITATION.cff) for the supplied citation metadata. The original [MIT code license](LICENSE) and [CC BY 4.0 data notice](LICENSE-DATA) are preserved. See the report for the unresolved difference between the first author's citation and copyright names. There is no assigned archive identifier in this edition.
