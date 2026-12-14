"""Include the offline assistant in the existing profile integrity job."""
from pathlib import Path
import runpy
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
ASSISTANT = ROOT / "atlas_assist"


class AssistantIntegration(unittest.TestCase):
    def test_offline_suite(self):
        # Use the documented interpreter flags and keep top-level module names
        # such as "domain" and "audit" out of the profile test process.
        for component in ("assist", "audit", "domain", "route"):
            self.assertTrue((ASSISTANT / f"check_{component}.py").is_file(), component)
        result = subprocess.run(
            [sys.executable, "-ISB", "-m", "unittest", "discover",
             "-s", "atlas_assist", "-p", "check_*.py"],
            cwd=ROOT, capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stderr, r"Ran [1-9][0-9]* tests? in ")

    def test_reviewed_assistant_files(self):
        # Check our own assistant, without importing any other repository.
        # Frequently edited source documents are monitored by the separate audit.
        audit = runpy.run_path(str(ASSISTANT / "audit.py"))
        files = audit["baseline"]()[audit["HUB"]]["files"]
        expected = {key for key in files if key.startswith("atlas_assist/")}
        actual = {
            file.relative_to(ROOT).as_posix()
            for file in ASSISTANT.iterdir()
            if file.suffix in {".py", ".json", ".md"} and file.name != "reviewed.json"
        }
        self.assertEqual(actual, expected)
        for name in sorted(expected):
            with self.subTest(path=name):
                self.assertEqual(audit["digest"](ROOT, name), files[name])
