"""Regression tests on recorded observations and the data-derived figure inputs."""

import unittest

import pandas as pd

from reproduce.common import ROOT, load, verify_runs


class StudyTests(unittest.TestCase):
    def test_wave_disjointness_and_exposure(self):
        main = load("t0v16-*")
        verify_runs(main, 37800)
        additional = load("t0v24a-*")
        verify_runs(additional, 94752)
        self.assertTrue(set(main.task_id).isdisjoint(additional.task_id))
        self.assertEqual(additional[additional.dataset == "mbpp"].claim_type.nunique(), 7)

    def test_visibility_blocks(self):
        d = load("t0v29-*")
        self.assertEqual(set(d.seed), {0})
        self.assertEqual(d.spec_vis.value_counts().to_dict(), {"none": 4050, "full": 4050})

    def test_published_coordinates(self):
        points = pd.read_csv(ROOT / "reference/figure3.csv")
        self.assertEqual(len(points), 12)
        self.assertEqual(int((points.pdf_rate != points.mean_rate.round(1)).sum()), 0)

        self.assertTrue(points.pdf_tokens.eq(points.mean_tokens.round()).all())

    def test_detector_sensitivity(self):
        d = pd.read_csv(ROOT / "reference/validation.csv").set_index("additional_exclusion")
        self.assertEqual(d.loc["V005", ["n", "tp", "fp", "fn", "tn"]].tolist(), [58, 31, 2, 3, 22])
        self.assertAlmostEqual(d.loc["V005", "agreement"], 53 / 58)

    def test_conditional_edits(self):
        d = pd.read_csv(ROOT / "reference/conditional_edits.csv")
        self.assertEqual(d.issues.tolist(), [36, 61])
        self.assertEqual(d.paired_edits.tolist(), [38, 79])

    def test_binary_and_three_way_labels_are_distinct(self):
        labels = pd.read_csv(ROOT / "reference/agreement.csv").set_index("coding")
        self.assertEqual(labels.loc["binary", "agree"], 59)
        self.assertEqual(labels.loc["three_category", "agree"], 57)

    def test_interval_scope_is_explicit(self):
        data = pd.read_csv(ROOT / "reference/intervals.csv")
        self.assertEqual(
            data.status.value_counts().to_dict(),
            {"matches": 41, "differs": 7, "sensitivity only": 4},
        )
        self.assertEqual(set(data[data.status == "differs"].table), {11})
        self.assertEqual(set(data[data.status == "sensitivity only"].table), {14})
        d = data[(data.table == 11) & (data.row == "Coder-14B / Removed API")].iloc[0]
        self.assertEqual((d.pdf_high, d.comparator_high), (13.9, 13.3))

    def test_repaired_attempts(self):
        from zipfile import ZipFile

        from reproduce.integrity import check_retry

        with ZipFile(ROOT / "provenance/originals.zip") as source:
            names = [
                name for name in source.namelist() if name.endswith("tasks_and_claims.json.gz")
            ]
            self.assertEqual(len(names), 3)
            for name in names:
                check_retry(name, source.read(name))

    def test_supplementary_models_disclose_failed_fits(self):
        data = pd.read_csv(ROOT / "reference/extended/gee_holm.csv")
        self.assertEqual(
            data.status.value_counts().to_dict(),
            {"estimated": 27, "nonconverged": 12, "undefined uncertainty": 3},
        )
        valid = data.status.eq("estimated")
        self.assertTrue(data.loc[~valid, ["OR", "lo", "hi", "p"]].isna().all().all())
        archived = pd.read_csv(ROOT / "data/analysis_outputs/review_2026_12/gee_holm.csv")
        pd.testing.assert_frame_equal(
            data.loc[valid, archived.columns], archived[valid], rtol=1e-6, atol=1e-8
        )

    def test_review_contrasts(self):
        for name in ["contrasts_3defs.csv", "holm_boot.csv"]:
            original = pd.read_csv(ROOT / "data/analysis_outputs/review_2026_12" / name)
            current = pd.read_csv(ROOT / "reference/extended" / name)
            pd.testing.assert_frame_equal(
                original, current, check_dtype=False, rtol=1e-7, atol=1e-8
            )
