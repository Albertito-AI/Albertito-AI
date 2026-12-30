"""Read-only drift check for the public repositories in the review inventory.

A match concerns selected Git blobs. It says nothing about production health.
The client requests tree metadata only and never downloads or runs remote code.
"""
import argparse
from collections import Counter
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BOUND = 12 * 1024 * 1024
HEX = re.compile("[0-9a-f]{40}")


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate key")
    return result


def inventory():
    data = json.loads((ROOT / "config/portfolio_review.json").read_bytes(), object_pairs_hook=unique)
    if len(data) != 36 or not isinstance(data, dict):
        raise ValueError("Expected 36 public projects outside the hub")
    for name, spec in data.items():
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}", name):
            raise ValueError("Invalid project name")
        if not HEX.fullmatch(spec["review_commit"]) or not re.fullmatch("[0-9a-f]{64}", spec["digest"]):
            raise ValueError("Invalid revision or digest")
        if not isinstance(spec["extra"], list) or not all(isinstance(p, str) for p in spec["extra"]):
            raise ValueError("Invalid path inventory")
        if spec.get("pending_digest") and not re.fullmatch("[0-9a-f]{64}", spec["pending_digest"]):
            raise ValueError("Invalid prior digest")
    return data


def tracked(path):
    return path.endswith(".py") or (path.startswith(".github/workflows/") and path.endswith((".yaml", ".yml")))


def digest(entries, extra):
    extra = set(extra)
    files = {}
    for row in entries:
        path = row["path"]
        if not (tracked(path) or path in extra):
            continue
        if row["type"] != "blob" or row["mode"] not in {"100644", "100755"} or path in files:
            raise ValueError("Unexpected file kind or repeated path")
        if not HEX.fullmatch(row["sha"]):
            raise ValueError("Invalid Git blob")
        files[path] = row["sha"]
    payload = json.dumps(sorted(files.items()), separators=(",", ":")).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def fetch(name):
    connection = http.client.HTTPSConnection("api.github.com", timeout=20)
    headers = {"User-Agent": "Atlas-public-review", "Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    try:
        connection.request("GET", f"/repos/Albertito-AI/{name}/git/trees/main?recursive=1", headers=headers)
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"HTTP {response.status}")
        data = response.read(BOUND + 1)
        if len(data) > BOUND:
            raise ValueError("Oversized tree")
        return json.loads(data, object_pairs_hook=unique)
    finally:
        connection.close()


def check(spec, tree):
    if tree.get("truncated") is not False or not tree.get("tree"):
        raise ValueError("Incomplete response")
    found = digest(tree["tree"], spec["extra"])
    if found == spec["digest"]:
        return "matched"
    if found == spec.get("pending_digest"):
        return "previous revision"
    return "review changes"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Read main tree metadata from GitHub")
    args = parser.parse_args()
    records = inventory()
    if not args.live:
        print(f"Validated {len(records)} inventory entries offline")
        return 0
    counts = Counter()
    for name, spec in records.items():
        try:
            state = check(spec, fetch(name))
        except (ValueError, KeyError, TypeError, OSError, http.client.HTTPException) as exc:
            state = "unverified"
            print(name, type(exc).__name__, file=sys.stderr)
        counts[state] += 1
        print(name, state, flush=True)
    print(json.dumps(counts, sort_keys=True))
    return int(bool(counts["review changes"] or counts["unverified"]))


if __name__ == "__main__":
    raise SystemExit(main())
