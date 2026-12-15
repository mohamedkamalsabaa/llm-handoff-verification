"""Behavioral tests for the numerical analysis and regression checks on the released cohort."""

import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from reproduce.common import DATA, ROOT, model_name, paired, support, verify_runs
from reproduce.measure import pass_summary, ratio
from reproduce.paper import Ledger
from reproduce.replay import offline_build


class NumericalTests(unittest.TestCase):
    def test_support_requires_both_conditions(self):
        self.assertTrue(support(5, 1, 8))
        self.assertTrue(support(-5, -9, -1))
        self.assertFalse(support(4.999, 2, 7))
        self.assertFalse(support(7, 0, 9))

    def test_invalid_crossover_is_undefined(self):
        self.assertTrue(math.isnan(ratio(-1, 8)))
        self.assertTrue(math.isnan(ratio(1, 0)))
        self.assertAlmostEqual(ratio(48, 682), 6.57534246575)

    def test_bootstrap_is_paired(self):
        effect = paired([0.25] * 7, np.random.default_rng(9))
        np.testing.assert_allclose(effect, [25, 25, 25])

    def test_bootstrap_rejects_missing(self):
        with self.assertRaises(ValueError):
            paired([0, np.nan], np.random.default_rng(0))

    def test_unknown_model_cannot_become_llama(self):
        with self.assertRaises(ValueError):
            model_name("unknown")

    def test_prevent_silent_pair_deletion(self):
        with self.assertRaises(ValueError):
            pass_summary(pd.DataFrame([[True, None]]))

    def test_weighting_changes_target(self):
        d = pd.DataFrame(
            [[1, 0, 0, 1], [1, 0, 0, 1], [0, 1, 0, 1]],
            index=pd.MultiIndex.from_tuples(
                [("a", 1), ("a", 1), ("a", 2)], names=["dataset", "task_id"]
            ),
            columns=pd.MultiIndex.from_product([["clean", "inject"], ["A1", "A3"]]),
        )
        self.assertAlmostEqual(pass_summary(d)["clean_delta"], -100 / 3)
        self.assertAlmostEqual(pass_summary(d, True)["clean_delta"], 0)

    def test_bad_detector_labels_are_rejected(self):
        d = pd.DataFrame(
            dict(x=[1], cond=["inject"], final_presence=[None], final_survival=[False])
        )
        with self.assertRaises(ValueError):
            verify_runs(d, 1, ["x"])

    def test_duplicate_rows_are_rejected(self):
        with self.assertRaises(ValueError):
            verify_runs(pd.DataFrame({"key": [1, 1]}), 2, ["key"])

    def test_rounding_and_negative_intervals(self):
        book = Ledger()
        book.check(4, "Wrong return type", "-10.2 [-13.4, -7.2]", [-10.21, -13.43, -7.22])
        self.assertTrue(all(row[-1] for row in book.rows))
        with self.assertRaises(ValueError):
            book.check(4, "Wrong return type", "-10.2", [-10, 1])


class ArchiveTests(unittest.TestCase):
    def test_notebooks_without_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            offline_build(Path(tmp))

    def test_sample_sizes(self):
        size = pd.read_csv(DATA / "paper_tables/runs_sample_sizes.csv")
        for cohort, n in [
            ("v24 A", 94752),
            ("v29", 8100),
            ("v16", 37800),
            ("v18", 9480),
            ("kit CE", 11376),
            ("kit SWE", 12384),
        ]:
            self.assertEqual(size[size.study.str.startswith(cohort)].runs.sum(), n)

    def test_reference_ledger(self):
        df = pd.read_csv(ROOT / "reference/ledger.csv")
        self.assertEqual(len(df), 690)
        self.assertTrue(df.match.all())
        self.assertEqual(set(df.table), set(range(2, 15)))

    def test_regression_targets(self):
        d = (
            pd.read_csv(ROOT / "reference/matched.csv")
            .query("method=='first'")
            .sort_values("model")
        )
        np.testing.assert_allclose(d.threshold.round(1), [14.1, 17.3, 6.6])
        d = pd.read_csv(ROOT / "reference/validation.csv")
        self.assertEqual(d.iloc[0][["tp", "fp", "fn", "tn"]].tolist(), [31, 2, 3, 23])
