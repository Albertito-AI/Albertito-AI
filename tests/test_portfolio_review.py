import json
from pathlib import Path
import runpy
import unittest

api = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/check_portfolio.py"))


class PortfolioReview(unittest.TestCase):
    def setUp(self):
        self.row = dict(path="a.py", type="blob", mode="100644", sha="a" * 40)
        self.spec = dict(extra=["requirements.txt"], digest=api["digest"]([self.row], []))

    def check(self, *entries):
        return api["check"](self.spec, {"truncated": False, "tree": list(entries)})

    def test_inventory(self):
        records = api["inventory"]()
        self.assertIn("bert-chan-sustained-listening", records)
        self.assertNotIn("Albertito-AI", records)
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}', object_pairs_hook=api["unique"])

    def test_change_addition_and_removal(self):
        for path in ("b.py", ".github/workflows/a.yml", ".github/workflows/b.yaml", "requirements.txt"):
            self.assertEqual(self.check(self.row, dict(self.row, path=path)), "review changes")
        other = dict(self.row, path="unrelated.txt")
        self.assertEqual(self.check(other), "review changes")
        self.assertEqual(self.check(other, self.row), "matched")
        self.assertEqual(self.check(dict(self.row, sha="b" * 40)), "review changes")

    def test_pending_is_separate(self):
        previous = dict(self.row, sha="b" * 40)
        self.spec["pending_digest"] = api["digest"]([previous], [])
        self.assertEqual(self.check(previous), "previous revision")
        self.assertEqual(self.check(self.row), "matched")

    def test_incomplete_is_unknown(self):
        for tree in ({}, {"tree": [self.row], "truncated": True}, {"tree": [], "truncated": False}):
            with self.assertRaises(ValueError):
                api["check"](self.spec, tree)
        for row in (dict(self.row, mode="120000"), dict(self.row, sha="bad"), self.row):
            with self.assertRaises(ValueError):
                self.check(self.row, row)

    @staticmethod
    def row_for(name):
        return {"owner": {"login": "Albertito-AI"}, "name": name,
                "private": False, "visibility": "public"}

    def test_public_inventory_paginates_and_detects_replacements(self):
        hub = self.row_for("Albertito-AI")
        rows = [hub] + [self.row_for("project" + str(i)) for i in range(100)]
        calls = []

        def page(path):
            calls.append(path)
            return rows[:100] if len(calls) == 1 else rows[100:]

        names = api["public_names"](page)
        self.assertEqual(len(names), 100)
        self.assertTrue(calls[-1].endswith("&page=2"))
        self.assertEqual(api["coverage"](names, names), {"new": 0, "absent": 0})
        replaced = (names - {"project1"}) | {"other"}
        self.assertEqual(api["coverage"](names, replaced), {"new": 1, "absent": 1})

    def test_public_inventory_rejects_ambiguous_or_nonpublic_data(self):
        hub = self.row_for("Albertito-AI")
        row = self.row_for("example")
        for rows in ([], {}, [row], [hub, row, self.row_for("Example")],
                     [hub, dict(row, visibility="private")], [hub, dict(row, private=True)],
                     [hub, dict(row, owner={"login": "external"})], [hub, self.row_for("../path")]):
            with self.assertRaises(ValueError):
                api["public_names"](lambda path: rows)

    def test_public_inventory_checks_names_without_case_sensitivity(self):
        names = api["public_names"](lambda path: [self.row_for("Albertito-AI"), self.row_for("Demo")])
        self.assertEqual(api["coverage"]({"DEMO": {}}, names), {"new": 0, "absent": 0})
