# Human assessment of claim survival

Section 3.5 uses Set A, a stratified sample of 60 programs. The authors report independent initial judgments followed by a review by the first author without changes. The archived files document the recorded judgments. They cannot establish the order of annotation or the history of edits.

Run `python data/detector_validation/validation.py` from the repository root after installing the analysis dependencies. The command reads the keyed programs and the two original workbooks. It leaves the sheets unchanged.

## Coding and denominators

- The blank workbook supplies the original prompt and code. The two rater workbooks supply separate decisions. The key joins each item to its original run.
- Binary survival is the union of `label_present` and `label_partial_or_mutated`. The three-category analysis distinguishes these positive classes.
- The binary decisions agree on 59/60 items (Cohen’s κ = 0.966). The three-category decisions agree on 57/60 (κ = 0.921).
- V151 remains a binary disagreement. It contributes to agreement estimation and is excluded from detector accuracy. No adjudicated label is inferred.
- The two filled sheets contain a transcription inconsistency in the claim field of V005. Retaining the recorded decisions yields 54/59 correct, with 31 true positives, 2 false positives, 3 false negatives and 23 true negatives. Excluding V005 as well yields 53/58 correct.
- The 40 supplementary Set B programs were selected for mutated outcomes. They are excluded from the Set A estimates.

The preliminary CSV utility in the historical review directory uses a different coding procedure. The workbook analysis above is the entry point for this manuscript.
