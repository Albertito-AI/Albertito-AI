"""Regression checks for exercises, source checks and the public directory."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reproduction"
SITE = ROOT / "site/projects"
api = runpy.run_path(str(SOURCE / "verify.py"))


class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids, self.destinations = [], []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if "id" in fields:
            self.ids.append(fields["id"])
        if fields.get("href", "").startswith("#try-"):
            self.destinations.append(fields["href"][1:])


class Exercises(unittest.TestCase):
    def test_coverage(self):
        rows = api["load"]()
        tracked = json.loads((ROOT / "config/portfolio_review.json").read_bytes())
        self.assertEqual(set(rows), set(tracked) | {"Albertito-AI"})
        self.assertEqual(len(rows), 38)
        for ref in json.loads((SOURCE / "comparisons/comparators.json").read_bytes()):
            r = rows[ref.pop("repository")]
            self.assertEqual(ref, r["comparison"])

    def test_render_and_links(self):
        sys.path.insert(0, str(SOURCE))
        try:
            render = runpy.run_path(str(SOURCE / "render.py"))
        finally:
            sys.path.pop(0)
        page = (SITE / "index.html").read_text(encoding="utf-8")
        rows = api["load"]()
        self.assertIn(render["contents"](rows), page)
        links = Links(page)
        self.assertEqual(len(links.ids), len(set(links.ids)))
        self.assertTrue(links.destinations)
        self.assertFalse(set(links.destinations) - set(links.ids))
        for name in ("directory.css", "directory.js", "check.js"):
            version = hashlib.sha256((SITE / name).read_bytes()).hexdigest()[:12]
            self.assertEqual(page.count(name + "?v=" + version), 1)

    def test_reject_ambiguous_records(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "example.json"
            for data in (b'{"a":1,"a":1}', b" " * (api["MAX"] + 1), b"[]"):
                f.write_bytes(data)
                with self.assertRaises(ValueError):
                    api["load"](f)
            row = next(iter(api["load"]().values()))
            for bad in ([row, row], [dict(row, files=row["files"] * 2)],
                        [dict(row, revision="main")], [dict(row, repository="../outside")],
                        [dict(row, comparison=dict(row["comparison"], url="file:///tmp"))]):
                f.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):
                    api["load"](f)

    def test_paths(self):
        for p in ("/a", "../a", "a//b", "x/./y", ".git/config", "a/../../b", "a\\b", "", "."):
            self.assertFalse(api["valid_path"](p), p)

    def test_source_identity(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "copy"
            item = {"path": "copy", "size": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}
            for data, state in ((b"abc", "match"), (b"bac", "different"), (b"ab", "different")):
                path.write_bytes(data)
                self.assertEqual(api["inspect_file"](d, item), state)
            path.unlink()
            self.assertEqual(api["inspect_file"](d, item), "unavailable")
            (Path(d) / "other").write_bytes(b"abc")
            try:
                path.symlink_to("other")
            except OSError:
                self.skipTest("Symbolic links are unavailable")
            self.assertEqual(api["inspect_file"](d, item), "unavailable")

    @unittest.skipUnless(shutil.which("node"), "Node required for JS checks")
    def test_browser_comparison(self):
        js = """
        const {checkBytes} = require('./check.js');
        const {createHash, webcrypto} = require('node:crypto');
        const {Blob} = require('node:buffer');
        const assert = require('node:assert/strict');
        const expected = createHash('sha256').update('abc').digest('hex');
        const digest = (a, b) => webcrypto.subtle.digest(a, b);
        (async () => {
          for (const [s, value] of [['abc','match'], ['bac','different'], ['a','different']])
            assert.equal(await checkBytes(new Blob([s]), expected, 3, digest), value);
          const giant = {size: 1048577, arrayBuffer: () => assert.fail('oversized read')};
          assert.equal(await checkBytes(giant, expected, giant.size, digest), 'unavailable');
          assert.equal(await checkBytes(giant, 'x', 3, digest), 'unavailable');
        })().catch(err => {console.error(err); process.exitCode=1;});
        """
        subprocess.run(["node", "-e", js], cwd=SITE, check=True, timeout=15)
