"""Offline invariants. Run with python -m unittest discover -s <this directory>."""
import hashlib
import json
import math
from pathlib import Path
import statistics
import tempfile
import unittest
from urllib.parse import urlsplit

import benchmark

ROOT = Path(__file__).resolve().parent


class BenchmarkEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))

    def test_comparator_scope(self):
        rows = json.loads((ROOT / "comparators.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 29)
        projects = {r["repository"] for r in rows}
        self.assertEqual(len(projects), 29)
        self.assertTrue(set(benchmark.REVISIONS) <= projects)
        for row in rows:
            self.assertEqual(set(row), {"repository", "comparator", "url", "task", "metric", "scope"})
            self.assertTrue(all(s.strip() for s in row.values()))
            url = urlsplit(row["url"])
            self.assertTrue(url.hostname and url.scheme == "https")

    def test_fail_on_source_change(self):
        self.assertEqual(self.report["revisions"], benchmark.REVISIONS)
        with tempfile.TemporaryDirectory() as owner:
            path = Path(owner) / "fixture"
            path.write_bytes(b"original")
            digest = hashlib.sha256(b"original").hexdigest()
            self.assertEqual(benchmark.checked_source(path, digest), b"original")
            path.write_bytes(b"modified")
            with self.assertRaises(ValueError):
                benchmark.checked_source(path, digest)

    def test_report_recalculates_from_samples(self):
        series = self.report["AlberTito-MasterMind"]["unweighted"] + self.report["atlas-quant"]["adjacent_changes"]
        self.assertEqual(len(series), 4)
        for row in series:
            for metric in ("max_error", "numpy_max_error"):
                self.assertTrue(0 <= row[metric] <= benchmark.TOLERANCE)
            timing = row["timing"]
            for label in ("project", "reference", "numpy"):
                samples = timing[label + "_ns"]
                self.assertEqual(len(samples), benchmark.PAIRS)
                self.assertTrue(all(math.isfinite(v) and v > 0 for v in samples))
                self.assertEqual(timing[label + "_median_ns"], statistics.median(samples))
            for label in ("reference", "numpy"):
                ratio = timing[label + "_median_ns"] / timing["project_median_ns"]
                self.assertEqual(round(ratio, 3), timing[label + "_over_project"])

    def test_calendar_and_missing_records(self):
        calendar = self.report["bert-chan-sustained-listening"]
        self.assertEqual(calendar["anchors"], 1827)
        self.assertEqual(calendar["review_dates"], 1827)
        self.assertEqual(calendar["window_pairs"], 5481)
        self.assertEqual([calendar["short_windows"], calendar["long_windows"]], [490, 490])
        self.assertIsNone(self.report["evtalbert"][0]["time_average"])
        self.assertTrue(all(row["rolling_max_error"] <= benchmark.TOLERANCE for row in self.report["evtalbert"]))
        cases = self.report["channel-income-os"]
        self.assertIsNone(cases["missing"]["observed_total"])
        self.assertEqual(cases["zero"]["observed_total"], 0)
        self.assertEqual(cases["partial"]["observed_total"], 3.5)
        self.assertEqual(cases["complete"]["observed_total"], 6.25)
        for row in cases.values():
            self.assertEqual(row["agrees"], row["observed_total"] == row["legacy_numeric_field"])

    def test_recovery_and_weighted_examples(self):
        data = self.report["atlas-quant"]["underflow_then_recovery"]
        self.assertEqual(data["project_final"], data["expected_final"])
        self.assertLessEqual(data["pandas_log_max_error"], benchmark.TOLERANCE)
        items = self.report["AlberTito-MasterMind"]["weighted"]
        self.assertEqual([r["axis"] for r in items], [0, 1, 2, -1])
        self.assertTrue(all(r["max_error"] <= benchmark.TOLERANCE for r in items))


if __name__ == "__main__":
    unittest.main()
