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

    def test_every_public_project_has_an_exact_lookup(self):
        rows = json.loads(Path(__file__).with_name("directory.json").read_text(encoding="utf-8"))
        for row in rows:
            query = " " + row["project"].swapcase() + " "
            result = assist.invoke("route", {"query": query})["result"]
            self.assertEqual([m["project"] for m in result["matches"]], [row["project"]])
            self.assertEqual(result["matches"][0]["basis"], "project name")

    def test_incidental_language_is_insufficient(self):
        for prompt in ("I would like to fly to Singapore", "What is new?",
                       "Help me write a report", "2025 2023", "Singapore Singapore"):
            with self.subTest(prompt=prompt):
                result = assist.invoke("route", {"query": prompt})["result"]
                self.assertEqual(result["matches"], [])

    def test_variants_and_unicode_width(self):
        for prompt, target in [("ＥＳＧ disclosure Thailand", "sg-th-disclosure-data"),
                               ("programme attendance", "sport-governance-and-administration"),
                               ("program attendance", "sport-governance-and-administration")]:
            result = assist.invoke("route", {"query": prompt})["result"]
            match = result["matches"][0]
            self.assertEqual(match["project"], target)
            self.assertEqual(match["basis"], "task vocabulary")
            self.assertGreaterEqual(len(match["matched"]), 2)

    def test_directory_index_refresh_and_result_isolation(self):
        import route
        import tempfile
        from unittest.mock import patch

        raw = route._DIRECTORY.read_bytes()
        records = json.loads(raw)
        query = records[0]["project"]
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "directory.json"
            directory.write_bytes(raw)
            with patch.object(route, "_DIRECTORY", directory):
                route._index.cache_clear()
                self.addCleanup(route._index.cache_clear)
                first = route.route(query)
                first["matches"][0]["fields"].append("changed")
                second = route.route(query)
                self.assertEqual(second["matches"][0]["fields"], records[0]["fields"])
                self.assertEqual(route._index.cache_info().hits, 1)
                records[0]["task"] = "Revised example task."
                directory.write_text(json.dumps(records), encoding="utf-8")
                changed = route.route(query)
                self.assertEqual(changed["matches"][0]["task"], records[0]["task"])
                self.assertNotEqual(second["directory_sha256"], changed["directory_sha256"])
                directory.write_bytes(b"invalid")
                with self.assertRaises(json.JSONDecodeError):
                    route.route(query)
                directory.unlink()
                with self.assertRaises(FileNotFoundError):
                    route.route(query)
