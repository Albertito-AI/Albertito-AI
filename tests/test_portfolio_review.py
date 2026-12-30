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
        self.assertEqual(len(api["inventory"]()), 36)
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
