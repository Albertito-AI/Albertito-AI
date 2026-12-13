import hashlib
from pathlib import Path
import tempfile
import unittest

from audit import audit, baseline, digest


class CheckoutReview(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "example"
        self.root.mkdir()
        self.file = self.root / "guide.md"
        self.file.write_bytes(b"Text\r\n")
        self.review = {"example": {"files": {"guide.md": hashlib.sha256(b"Text\n").hexdigest()}}}

    def test_changes_and_line_endings(self):
        self.assertEqual(audit([self.root], self.review)["matches"], 1)
        self.file.write_text("New text", encoding="utf-8")
        self.assertEqual(audit([self.root], self.review)["projects"][0]["changed"], ["guide.md"])

    def test_missing_file_and_checkout(self):
        self.file.unlink()
        self.assertEqual(audit([self.root], self.review)["projects"][0]["unavailable"], ["guide.md"])
        self.root.rmdir()
        self.assertEqual(audit([self.root], self.review)["projects"][0]["status"], "unavailable")

    def test_refuse_unknown_and_repeated_checkout(self):
        with self.assertRaises(ValueError):
            audit([self.root], {})
        with self.assertRaises(ValueError):
            audit([self.root, self.root], self.review)

    def test_path_and_size_boundaries(self):
        for name in ("../secret", "/tmpfile", "C:/outside", "other\\file"):
            with self.assertRaises(ValueError):
                digest(self.root, name)
        self.file.write_bytes(b"a" * 262145)
        self.assertEqual(audit([self.root], self.review)["matches"], 0)

    def test_symlink_target_does_not_count(self):
        other = self.root.parent / "other"
        self.file.rename(other)
        try:
            self.file.symlink_to(other)
        except OSError:
            self.skipTest("Symbolic links unavailable")
        self.assertEqual(audit([self.root], self.review)["matches"], 0)

    def test_review_and_connector_agree(self):
        data = baseline()
        self.assertIn("Albertito-AI", data)
        self.assertTrue(all(p["files"] for p in data.values()))
