"""Offline checks for the public directory, Pages links and web artefacts."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from urllib.parse import unquote, urljoin, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
BASE = "https://albertito-ai.github.io/Albertito-AI/"
GITHUB = "https://github.com/Albertito-AI/"


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.projects = []
        self.urls = []
        self.ids = []
        self.papers = []
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if "data-project" in attrs:
            self.projects.append(attrs["data-project"])
        if "data-paper" in attrs:
            self.papers.append(attrs["href"])
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for attr in ("href", "src"):
            if attrs.get(attr):
                self.urls.append(attrs[attr])


class PublicRoutes(unittest.TestCase):
    def test_directory_matches_inventory_and_links(self):
        doc = Document(SITE / "projects/index.html")
        projects = json.loads((ROOT / "config/portfolio_review.json").read_text())
        self.assertCountEqual(doc.projects, [*projects, "Albertito-AI"])
        for project in doc.projects:
            self.assertIn(GITHUB + project, doc.urls)
        for url in doc.papers:
            self.assertTrue(url.startswith(GITHUB))
            self.assertIn(url[len(GITHUB):].split("/")[0], doc.projects)
        self.assertEqual(len(doc.papers), len(set(doc.papers)))
        self.assertIn("../projects/", Document(SITE / "lab/index.html").urls)
        self.assertIn(BASE + "projects/", (SITE / "sitemap.xml").read_text())
        self.assertIn(BASE + "projects/", (ROOT / "wiki/Home.md").read_text())

    def test_directory_versions_match_the_served_files(self):
        directory = SITE / "projects"
        doc = Document(directory / "index.html")
        for name in ("directory.js", "directory.css"):
            version = hashlib.sha256((directory / name).read_bytes()).hexdigest()[:12]
            refs = [ref for ref in doc.urls if urlsplit(ref).path == name]
            self.assertEqual(refs, [f"{name}?v={version}"])

    def test_every_local_page_asset_and_link_exists(self):
        # Some fragments are application routes. Check file targets here and
        # leave dynamic state to the browser tests.
        for path in SITE.rglob("*.html"):
            doc = Document(path)
            self.assertEqual(len(doc.ids), len(set(doc.ids)), path)
            for ref in doc.urls:
                dest = urljoin(BASE + path.relative_to(SITE).as_posix(), ref)
                if not dest.startswith(BASE):
                    continue
                rel = unquote(urlsplit(dest[len(BASE):]).path)
                target = (SITE / rel).resolve()
                self.assertTrue(target.is_relative_to(SITE), (path, ref))
                if target.is_dir():
                    target = target / "index.html"
                self.assertTrue(target.is_file(), (path, ref))

    def test_current_web_manifest(self):
        folder = SITE / "math-arcade/applied-physics"
        files = [f for f in folder.iterdir()
                 if f.is_file() and not f.name.startswith(".") and f.name != "SHA256SUMS"]
        self.assertTrue(files)
        lines = (folder / "SHA256SUMS").read_text().splitlines()
        self.assertCountEqual(lines, [
            hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name for f in files
        ])

    @unittest.skipUnless(shutil.which("node"), "Node is required for the browser filter")
    def test_paper_and_topic_filters(self):
        js = """const assert = require('node:assert/strict');
        const {matches} = require('./directory.js');
        const test = (query,subject,papers) =>
          matches('Atlas', 'Check a citation pinpoint', 'Law', true, query, subject, papers);
        assert.equal(test('  ATLAS   pinpoint ', 'Law', true), true);
        assert.equal(test('pinpoint', 'Music', false), false);
        assert.equal(test('pinpoint missing', '', false), false);
        assert.equal(test('', '', false), true);
        assert.equal(matches('Test','Book','Law',false,'','',true), false);
        """
        subprocess.run(["node", "-e", js], cwd=SITE / "projects", timeout=20, check=True)
