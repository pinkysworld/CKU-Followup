"""Targeted scientific invariants and missing-path regression tests (unittest)."""
import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cku_sim.analysis.audit_paths import file_path_issue, normalise_audit_file_path, validated_file_path_rows

spec = importlib.util.spec_from_file_location("reanalyze_supporting", ROOT / "revision/reanalyze_supporting.py")
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


class AuditPathRegressionTests(unittest.TestCase):
    def test_missing_scalars_do_not_become_paths(self):
        for value in [None, float("nan"), np.nan, pd.NA, pd.NaT, "", "  ", "nan", "NULL", "None", "<NA>"]:
            with self.subTest(value=repr(value)):
                self.assertEqual(normalise_audit_file_path(value), "")
                self.assertTrue(file_path_issue(value))

    def test_legitimate_source_names_are_preserved(self):
        for value in ["nan.py", "null.c", "src/nan.go", "None.cpp", "src/nan", "  src/foo.py  "]:
            self.assertEqual(normalise_audit_file_path(value), value.strip())

    def test_quarantine_does_not_mutate_input(self):
        original = pd.DataFrame({"file_path": ["nan", " src/file.c ", pd.NA], "label": [1, 0, 1]})
        copy = original.copy(deep=True)
        good, bad = validated_file_path_rows(original)
        pd.testing.assert_frame_equal(original, copy)
        self.assertEqual(good.file_path.tolist(), ["src/file.c"])
        self.assertEqual(bad.file_path_issue.tolist(), ["text_missing_sentinel", "missing_value"])

    def test_released_phantom_paths_do_not_appear_in_frozen_panels(self):
        audit = pd.read_csv(ROOT / "data/processed/security_event_file_audit_curated.csv", keep_default_na=False)
        good, bad = validated_file_path_rows(audit[audit.review_decision == "accept"])
        self.assertEqual((len(good), len(bad)), (381, 5))
        self.assertEqual(set(bad.file_path), {"nan"})
        for filename in ["train_file_level_dataset.csv", "holdout_file_level_dataset.csv"]:
            frame = pd.read_csv(ROOT / "data/results/e20_external_replication__expanded7_with_gitea__audited_v1" / filename)
            self.assertFalse(frame.file_path.isna().any())
            self.assertFalse(frame.file_path.eq("nan").any())


class StatisticalInvariants(unittest.TestCase):
    def test_four_cluster_sign_flip_resolution(self):
        frame = pd.DataFrame({"repo": list("abcd"), "delta": [-1., -2., -3., -4.]})
        result = analysis.group_inference(frame, "delta", n_boot=100)
        self.assertEqual(result["sign_patterns"], 16)
        self.assertEqual(result["sign_flip_two_sided_p"], .125)

    def test_forward_label_open_closed_boundaries(self):
        anchors = pd.DataFrame({"repo": ["r"], "file_path": ["a.py"], "anchor_date": ["2020-01-01"], "label": [0]})
        audit = pd.DataFrame({"repo": ["r"] * 3, "file_path": ["a.py"] * 3,
                              "published_at": ["2020-01-01", "2020-01-02", "2020-01-03"],
                              "advisory_id": ["at_anchor", "at_horizon", "beyond_horizon"]})
        result = analysis.relabel(anchors, audit, 1)
        self.assertEqual(result.label.tolist(), [1])
        self.assertEqual(result.relabeled_future_event_ids.tolist(), ["at_horizon"])

    def test_binary_scoring_identities(self):
        frame = pd.DataFrame({"label": [0, 1], "probability": [.2, .2]})
        result = analysis.endpoint_values(frame, "probability")
        np.testing.assert_allclose(result.underprediction_loss, [0, .8])
        np.testing.assert_allclose(result.positive_log_loss, [0, -np.log(.2)])
        np.testing.assert_allclose(result.log_loss, [-np.log(.8), -np.log(.2)])
        np.testing.assert_allclose(result.brier, [.04, .64])


if __name__ == "__main__":
    unittest.main()
