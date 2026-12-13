import json
from pathlib import Path
import unittest

import assist


class RoutingTests(unittest.TestCase):
    def test_specific_tasks(self):
        for phrase, target in [
            ("find duplicate citation identifiers", "atlas-footnote-organiser"),
            ("which claims depend on a sole source", "policykit"),
            ("SSRN reference page pinpoint", "atlas-footnote-organiser"),
            ("Thai ESG targets in 2025", "sg-th-disclosure-data"),
            ("journal article pagination", "open-humanities-journal"),
            ("missing follow up and attendance", "sport-governance-and-administration"),
            ("rebalance video frames", "cohortframe"),
            ("transaction fees in a backtest", "atlas-quant"),
            ("air quality in Singapore", "haze-lens"),
            ("modular proof for integer equations", "atlas-open-mathematics"),
        ]:
            with self.subTest(phrase=phrase):
                result = assist.invoke("route", {"query": phrase})["result"]
                self.assertEqual(result["matches"][0]["project"], target)

    def test_abstention_and_limit(self):
        no_match = assist.invoke("route", {"query": "how to grow carrots"})["result"]
        self.assertEqual(no_match["matches"], [])
        one = assist.invoke("route", {"query": "citation source", "limit": 1})["result"]
        self.assertEqual(len(one["matches"]), 1)

    def test_catalogue_names_and_coverage(self):
        rows = json.loads(Path(__file__).with_name("directory.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), len({r["project"] for r in rows}))
        for row in rows:
            self.assertRegex(row["project"], r"^[A-Za-z0-9_.-]+$")
            self.assertTrue(row["fields"])

    def test_config_only_accepts_known_profiles(self):
        from connect import configuration
        import tempfile
        self.assertEqual(list(configuration([])["mcpServers"]), ["Albertito-AI"])
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "atlas_assist"
            folder.mkdir()
            (folder / "project.json").write_text('{"project":"policykit"}', encoding="utf-8")
            for file in ("assist.py", "domain.py"):
                (folder / file).write_text("raise AssertionError()", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "changed companion"):
                configuration([Path(tmp)])
