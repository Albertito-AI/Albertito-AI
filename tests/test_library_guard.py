"""Offline publication gate checks, using synthetic publisher deposits."""
import copy
import datetime as dt
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guard", ROOT / "scripts/library/check_refresh.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
p = guard.pipeline


def work(n):
    return {"DOI": f"10.5555/guard-{n}", "title": [f"Sustainability disclosure study {n}"],
            "author": [{"family": "Scholar"}], "publisher": "Example University",
            "container-title": ["Example Journal"], "published": {"date-parts": [[2025, 1, 2]]},
            "type": "journal-article"}


def documents(library, history):
    entry = {"checked_at": library["generated_at"], "status": library["status"],
             "changes": library["changes"], "total": len(library["items"]),
             "workflow_url": library.get("workflow_url")}
    return [library, p.review_queue(library), {"schema_version": 1, "runs": (history + [entry])[-365:]}]


class GateTests(unittest.TestCase):
    def setUp(self):
        self.config = p.load_json(ROOT / "config/library_sources.json")
        self.config["sources"] = self.config["sources"][:1]
        self.config["daily_limit"] = 1
        self.config["recheck_limit"] = 0
        self.first = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
        self.old = documents(self.build({}, self.first, [work(1), work(2)]), [])
        self.new = documents(self.build(self.old[0], self.first + dt.timedelta(days=1), []),
                             self.old[2]["runs"])

    def build(self, old, when, works):
        fixture = [({"items": works}, "a" * 64), ({"items": []}, "b" * 64)]
        with patch.object(p, "fetch_json", side_effect=fixture):
            responses, checks = p.get_responses(self.config, old, when)
        return p.build_library(self.config, [], {"items": []}, old, responses, when, checks)

    def assess(self):
        return guard.assess(self.old, self.new, {"items": []}, self.config)

    def test_admission_keeps_record_identity(self):
        self.assertEqual(self.assess()["added"], 1)
        self.assertEqual(self.old[0]["pending"][0]["id"], self.new[0]["items"][0]["id"])

    def test_timestamp_only_is_not_an_improvement(self):
        self.new = documents(self.build(self.old[0], self.first + dt.timedelta(hours=1), []),
                             self.old[2]["runs"])
        self.assertFalse(self.assess()["improved"])

    def test_no_change_is_not_an_improvement(self):
        self.new = copy.deepcopy(self.old)
        self.assertFalse(self.assess()["improved"])

    def test_null_curated_date_is_not_an_improvement(self):
        record = copy.deepcopy(self.old[0]["items"][0])
        record.update(publication_date=None, authors=None, origin="curated_reference",
                      review_status="source_inspected")
        self.assertFalse(guard.check_record(record, copy.deepcopy(record), False))

    def test_source_or_receipt_failure_prevents_publication(self):
        for key in ("source", "query", "missing", "degraded"):
            with self.subTest(case=key):
                damaged = copy.deepcopy(self.new)
                if key == "source":
                    damaged[0]["source_runs"][0]["status"] = "failed"
                elif key == "query":
                    damaged[0]["source_runs"][0]["queries"][1]["status"] = "failed"
                elif key == "missing":
                    damaged[0]["source_runs"] = []
                else:
                    damaged[0]["status"] = "degraded"
                with self.assertRaises(ValueError):
                    guard.assess(self.old, damaged, {"items": []}, self.config)

    def test_no_removal_even_if_total_is_unchanged(self):
        self.new[0]["items"].pop()
        self.new[1] = p.review_queue(self.new[0])
        with self.assertRaisesRegex(ValueError, "Published entry"):
            self.assess()

    def test_no_dropping_pending_record(self):
        self.new[0]["items"].pop(0)
        self.new[1] = p.review_queue(self.new[0])
        with self.assertRaisesRegex(ValueError, "Pending entry"):
            self.assess()

    def test_no_silent_loss_of_links_or_populated_fields(self):
        for field, replacement in (("links", self.new[0]["items"][-1]["links"][:1]),
                                   ("venue", " "), ("description", ""),
                                   ("title", "Another title"), ("metadata_sha256", "0" * 64)):
            with self.subTest(field=field), patch.dict(self.new[0]["items"][-1], {field: replacement}):
                self.new[1] = p.review_queue(self.new[0])
                with self.assertRaises(ValueError):
                    self.assess()

    def test_citation_url_and_author_order_preserved(self):
        r = self.new[0]["items"][-1]
        with patch.dict(r["citation"], {"url": "https://example.org/replaced"}):
            with self.assertRaises(ValueError):
                self.assess()
        with patch.dict(r, {"authors": ["Other"]}):
            with self.assertRaises(ValueError):
                self.assess()

        original = dict(r, authors=["Scholar", "Colleague"])
        with self.assertRaisesRegex(ValueError, "Author order"):
            guard.check_record(original, dict(original, authors=["Colleague", "Scholar"]), False)

    def test_review_queue_and_history_consistency(self):
        self.new[1]["items"].pop()
        with self.assertRaisesRegex(ValueError, "Editorial queue"):
            self.assess()
        self.new[1] = p.review_queue(self.new[0])
        self.new[2]["runs"].pop(0)
        with self.assertRaisesRegex(ValueError, "History"):
            self.assess()

    def test_new_warning_is_reported_and_prior_warning_is_retained(self):
        self.new = documents(self.build(self.old[0], self.first + dt.timedelta(hours=1), []),
                             self.old[2]["runs"])
        r = self.new[0]["items"][0]
        r.update(review_status="needs_review", review_note="Publisher correction")
        self.new[0]["stats"]["needs_review"] = 1
        self.new[1] = p.review_queue(self.new[0])
        self.assertEqual(self.assess()["enriched"], 1)
        self.old[0]["items"][0].update(review_status="needs_review", review_note="Issuer note")
        self.old[1] = p.review_queue(self.old[0])
        r["review_status"] = "metadata_only"
        self.new[1] = p.review_queue(self.new[0])
        with self.assertRaisesRegex(ValueError, "Lost review"):
            self.assess()

    def test_rolling_history(self):
        self.old[2]["runs"] = [{"index": i} for i in range(365)]
        self.new = documents(self.new[0], self.old[2]["runs"])
        self.assertTrue(self.assess()["improved"])
        self.new[2]["runs"][0]["index"] = 99
        # Force different objects since these synthetic histories share references.
        self.old[2]["runs"] = [{"index": i} for i in range(365)]
        with self.assertRaisesRegex(ValueError, "History"):
            self.assess()

    def test_other_site_edits_block_automation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for path, data in zip(guard.FILES, self.old):
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(data), encoding="utf-8")
            css = root / "site/lab/styles.css"
            css.write_text("body {}", encoding="utf-8")
            def git(*args):
                subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
            git("init", "-q")
            git("add", "site")
            git("-c", "user.name=Guard", "-c", "user.email=tests@example.invalid", "commit", "-qm", "Fixture")
            self.assertEqual(guard.baseline("HEAD", root)[1], self.old)
            css.write_text("body { display: none }", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "tracked"):
                guard.baseline("HEAD", root)
            css.write_text("body {}", encoding="utf-8")
            (css.parent / "extra.js").touch()
            with self.assertRaisesRegex(ValueError, "Unexpected site"):
                guard.baseline("HEAD", root)
