"""Read-only drift check for the public repositories in the review inventory.

A match concerns selected Git blobs. It says nothing about production health.
The client requests public repository and tree metadata only and never downloads or runs remote code.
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
    if not isinstance(data, dict) or not data or "Albertito-AI" in data:
        raise ValueError("Expected a non-empty inventory outside the hub")
    if len({n.casefold() for n in data}) != len(data):
        raise ValueError("Duplicate repository name")
    for name, spec in data.items():
        if name.casefold() == "albertito-ai" or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}", name):
            raise ValueError("Invalid project name")
        if not isinstance(spec, dict) or not all(
            isinstance(spec.get(k), str) for k in ("review_commit", "digest")
        ):
            raise ValueError("Incomplete review record")
        if not HEX.fullmatch(spec["review_commit"]) or not re.fullmatch("[0-9a-f]{64}", spec["digest"]):
            raise ValueError("Invalid revision or digest")
        if not isinstance(spec["extra"], list) or not all(isinstance(p, str) for p in spec["extra"]):
            raise ValueError("Invalid path inventory")
        paths = spec["extra"]
        if len(paths) != len(set(paths)) or any(
            "\\" in path or set(path.split("/")) & {"", ".", "..", ".git"} for path in paths
        ):
            raise ValueError("Repeated or invalid review path")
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


def request_json(path):
    connection = http.client.HTTPSConnection("api.github.com", timeout=20)
    headers = {"User-Agent": "Atlas-public-review", "Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    try:
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"HTTP {response.status}")
        data = response.read(BOUND + 1)
        if len(data) > BOUND:
            raise ValueError("Oversized tree")
        return json.loads(data, object_pairs_hook=unique)
    finally:
        connection.close()


def fetch(name):
    return request_json(f"/repos/Albertito-AI/{name}/git/trees/main?recursive=1")


def public_names(get=request_json):
    """Enumerate public repositories, including forks. Never read a private tree."""
    names = set()
    for page in range(1, 101):
        rows = get("/users/Albertito-AI/repos?type=owner&sort=full_name&direction=asc"
                   f"&per_page=100&page={page}")
        if not isinstance(rows, list) or len(rows) > 100:
            raise ValueError("Invalid public project list")
        for row in rows:
            if (not isinstance(row, dict) or row.get("private") is not False
                    or row.get("visibility") != "public"
                    or (row.get("owner") or {}).get("login") != "Albertito-AI"):
                raise ValueError("Unexpected visibility or owner")
            name = row["name"]
            if (not isinstance(name, str)
                    or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,99}", name)
                    or name.casefold() in names):
                raise ValueError("Unexpected or repeated public project")
            names.add(name.casefold())
        if len(rows) < 100:
            if "albertito-ai" not in names:
                raise ValueError("Public list is missing the hub")
            return names - {"albertito-ai"}
    raise ValueError("Public repository list incomplete")


def coverage(records, public):
    known = {name.casefold() for name in records}
    return {"new": len(public - known), "absent": len(known - public)}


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
    try:
        public = public_names()
    except (ValueError, KeyError, TypeError, AttributeError, OSError, http.client.HTTPException) as exc:
        print("Cannot establish public inventory:", type(exc).__name__, file=sys.stderr)
        return 1
    changes = coverage(records, public)
    print("Public inventory", json.dumps(changes, sort_keys=True))
    counts = Counter()
    for name, spec in records.items():
        if name.casefold() not in public:
            counts["unverified"] += 1
            continue
        try:
            state = check(spec, fetch(name))
        except (ValueError, KeyError, TypeError, OSError, http.client.HTTPException) as exc:
            state = "unverified"
            print(name, type(exc).__name__, file=sys.stderr)
        counts[state] += 1
        print(name, state, flush=True)
    print(json.dumps(counts, sort_keys=True))
    return int(bool(any(changes.values()) or counts["review changes"] or counts["unverified"]))


if __name__ == "__main__":
    raise SystemExit(main())
