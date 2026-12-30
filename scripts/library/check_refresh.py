"""Offline pre-publication gate. Exit 0 for an improvement, 3 for no gain, 1 for risk."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("library_pipeline", Path(__file__).with_name("refresh.py"))
pipeline = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pipeline)
FILES = tuple("site/lab/data/" + name for name in (
    "library.json", "library-review-queue.json", "library-history.json"
))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args, root=ROOT):
    return subprocess.check_output(["git", *args], cwd=root, timeout=30)


def baseline(ref, root=ROOT):
    require(ref == "HEAD" or re.fullmatch("[0-9a-f]{40}", ref), "Expected HEAD or a full commit")
    sha = git("rev-parse", "--verify", ref + "^{commit}", root=root).decode().strip()
    require(sha == git("rev-parse", "HEAD", root=root).decode().strip(), "Checkout advanced")
    changed = git("diff", "--name-only", "-z", sha, "--", root=root).decode().split("\0")
    require(set(changed) <= set(FILES) | {""}, "Unexpected tracked files changed")
    require(not git("ls-files", "-o", "-z", "--", "site", root=root), "Unexpected site file")
    result = []
    for name in FILES:
        target = root / name
        require(target.resolve() == target.absolute() and target.is_file(), "Invalid snapshot path")
        result.append(pipeline._read_json(git("show", sha + ":" + name, root=root).decode("utf-8")))
    return sha, result


def populated(value):
    return bool(value.strip()) if isinstance(value, str) else value not in (None, [], {})


def preserve(old, new, field=""):
    """Protect existing populated fields, URL values, list members and timestamp order."""
    for key, value in old.items():
        if not populated(value):
            continue
        other = new.get(key)
        name = field + key
        require(populated(other) and type(value) is type(other), "Lost field " + name)
        if isinstance(value, dict):
            preserve(value, other, name + ".")
        elif isinstance(value, list):
            require(all(v in other for v in value), "Lost list member in " + name)
        elif key == "url" or key.endswith("_url"):
            require(value == other, "Changed link in " + name)
        elif key in {"checked_at", "last_metadata_check", "last_metadata_attempt", "last_update_notice_check"}:
            require(pipeline.timestamp(other) >= pipeline.timestamp(value), "Older " + name)


def check_record(old, new, promoted):
    preserve(old, new)
    for key in ("id", "origin", "doi", "type", "work_type", "discovery_source_id",
                "discovered_at", "title", "publisher", "rights", "limitation", "use_for"):
        require(old.get(key) == new.get(key), "Record requires manual review for " + key)
    if not promoted:
        require(old["added_at"] == new["added_at"], "Changed admission date")
    require(new["review_status"] in {old["review_status"], "needs_review"}, "Lost review qualification")
    if new["review_status"] == "needs_review":
        require(bool(new.get("review_note", "").strip()), "Missing review explanation")
    if old.get("authors"):
        remaining = iter(new["authors"])
        require(all(a in remaining for a in old["authors"]), "Author order changed")
    if old.get("venue"):
        require(old["venue"] == new["venue"], "Changed venue")
    if old.get("publication_date"):
        date = old["publication_date"]
        require(new["publication_date"] == date or new["publication_date"].startswith(date + "-"),
                "Publication date replaced or less precise")
    return (new["review_status"] != old["review_status"]
            or len(new.get("authors") or []) > len(old.get("authors") or [])
            or len(new.get("links", [])) > len(old.get("links", []))
            or len(new.get("publication_date") or "") > len(old.get("publication_date") or "")
            or (not old.get("venue") and bool(new.get("venue"))))


def verify_crossref(record):
    doi = pipeline.item_doi(record)
    citation = record["citation"]
    require(doi == record["doi"] == citation["doi"] and citation["url"] == pipeline.doi_url(doi)
            and record["verification"]["source_url"] == pipeline.work_url(doi), "Inconsistent DOI links")
    require({citation["url"], record["verification"]["source_url"]} <= {v["url"] for v in record["links"]},
            "Missing publication or source link")
    require(all(isinstance(a, str) and a.strip() for a in record["authors"])
            and record["title"] in citation["text"] and citation["url"] in citation["text"],
            "Incomplete bibliographic data")
    fields = {k: record[k] for k in ("title", "authors", "publisher", "venue", "publication_date", "doi")}
    encoded = json.dumps(fields, ensure_ascii=False, sort_keys=True).encode()
    require(hashlib.sha256(encoded).hexdigest() == record["metadata_sha256"], "Metadata digest mismatch")


def assess(before, after, catalog, config):
    old, old_queue, old_history = before
    new, queue, history = after
    for snapshot, work in ((old, old_queue), (new, queue)):
        pipeline.validate_library(snapshot, catalog)
        require(work == pipeline.review_queue(snapshot), "Editorial queue does not match library")
    require(new["status"] == "ok" and new.get("refresh_mode") == "network", "Incomplete refresh")
    if before == after:
        return {"improved": False, "reason": "unchanged"}
    now = new["generated_at"]
    require(pipeline.timestamp(now) > pipeline.timestamp(old["generated_at"])
            and new.get("last_successful_refresh") == now, "Refresh is not newer")
    require(old["superseded_records"] == new["superseded_records"], "Archive changed")
    require(old["scope_note"] == new["scope_note"], "Scope changed")
    wanted = {s["id"] for s in config["sources"]}
    if config["recheck_limit"] and any(i["origin"] == "crossref" for i in old["items"]):
        wanted.add("known-record-rechecks")
    receipts = new["source_runs"]
    require({s["id"] for s in receipts} == wanted and len(receipts) == len(wanted), "Missing source receipt")
    for receipt in receipts:
        require(receipt["status"] == "ok" and receipt["checked_at"] == now
                and not receipt.get("failed_checks") and not receipt.get("error"), "Source health failure")
        if receipt["id"] == "known-record-rechecks":
            require(receipt["discovered"] == min(config["recheck_limit"], old["stats"]["metadata_records"]),
                    "Incomplete known record checks")
            continue
        queries = receipt["queries"]
        require(len(queries) == 2 and {q["mode"] for q in queries} == {"recent", "historical"}
                and all(q["status"] == "ok" and q["checked_at"] == now
                        and pipeline.approved_api_url(q["url"])
                        and re.fullmatch("[0-9a-f]{64}", q["response_sha256"]) for q in queries),
                "Incomplete discovery receipts")
    prior = {r["id"]: r for r in old["items"]}
    published = {r["id"]: r for r in new["items"]}
    pending = {r["id"]: r for r in new["pending"]}
    require(prior.keys() <= published.keys(), "Published entry removed or demoted")
    require({r["id"] for r in old["pending"]} <= published.keys() | pending.keys(), "Pending entry lost")
    enriched = 0
    for r in old["items"] + old["pending"]:
        key = r["id"]
        better = check_record(r, published.get(key) or pending[key], key not in prior and key in published)
        enriched += int(better and key in prior)
    for r in new["items"] + new["pending"]:
        if r["origin"] == "crossref":
            verify_crossref(r)
    added = published.keys() - prior.keys()
    require(added == set(new["changes"]["added"]), "Additions do not match receipt")
    stats = new["stats"]
    require(stats["total"] == len(published) and stats["pending"] == len(pending)
            and stats["added_this_run"] == len(added)
            and stats["needs_review"] == sum(r["review_status"] == "needs_review" for r in new["items"])
            and stats["metadata_records"] == sum(r["origin"] == "crossref" for r in new["items"])
            and stats["curated_references"] == sum(r["origin"] == "curated_reference" for r in new["items"]),
            "Incorrect public counts")
    entry = {"checked_at": now, "status": new["status"], "changes": new["changes"],
             "total": len(published), "workflow_url": new.get("workflow_url")}
    expected = (old_history["runs"] + [entry])[-365:]
    require(history == {**old_history, "runs": expected}, "History changed outside its rolling window")
    return {"improved": bool(added or enriched), "published_records": len(published),
            "added": len(added), "enriched": enriched, "pending": len(pending)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args(argv)
    sha = ""
    try:
        sha, before = baseline(args.base)
        report = assess(before, [pipeline.load_json(ROOT / name) for name in FILES],
                        pipeline.load_json(ROOT / "site/lab/data/catalog.json"),
                        pipeline.load_json(ROOT / "config/library_sources.json"))
        code = 0 if report["improved"] else (1 if args.require_improvement else 3)
    except (ValueError, OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        report = {"improved": False, "blocked": str(exc)}
        code = 1
    print(json.dumps({**report, "base": sha, "publish": code == 0}, sort_keys=True))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"base={sha}\npublish={str(code == 0).lower()}\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
