"""Compare selected public checkouts with the reviewed files, without running their code."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

HERE = Path(__file__).resolve().parent
MAX_BYTES = 262144


def read_file(root, name):
    """Read a single bounded regular file below a stable, trusted checkout."""
    parts = PurePosixPath(name)
    if not parts.parts or parts.is_absolute() or ".." in parts.parts or "\\" in name or ":" in name:
        raise ValueError("Unexpected path in baseline")
    path = root
    for part in parts.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError("Symlink in reviewed path")
    if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Missing or unsuitable file")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Oversized file")
    return raw.replace(b"\r\n", b"\n")


def digest(root, name):
    return hashlib.sha256(read_file(root, name)).hexdigest()


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate field in review data")
    return result


COMPANION = {"project.json", "assist.py", "domain.py"}
HUB = "Albertito-AI"


def validate(data, public):
    """Require complete connector records even when both lists are edited together."""
    names = [row["project"] for row in public]
    if HUB not in data or len(set(names)) != len(names) or set(data) != set(names):
        raise ValueError("Invalid or inconsistent project list")
    for row in public:
        name = row["project"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name):
            raise ValueError("Unexpected project name")
        files = data[name]["files"]
        if not isinstance(files, dict) or not all(
            isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value)
            for value in files.values()
        ):
            raise ValueError("Invalid file digest")
        expected = {"atlas_assist/" + p for p in COMPANION}
        if not expected.issubset(files):
            raise ValueError("Incomplete companion snapshot")
        hashes = row["hashes"]
        if not isinstance(hashes, dict) or set(hashes) != (set() if name == HUB else COMPANION):
            raise ValueError("Unexpected connector file list")
        for file, known in hashes.items():
            if files["atlas_assist/" + file] != known:
                raise ValueError("Connector and review snapshot disagree")


def baseline():
    data = json.loads(read_file(HERE, "reviewed.json").decode(), object_pairs_hook=unique)
    public = json.loads(read_file(HERE, "directory.json").decode(), object_pairs_hook=unique)
    validate(data, public)
    hub = data[HUB]["files"]
    for file in ("assist.py", "route.py", "domain.py", "project.json", "directory.json"):
        path = "atlas_assist/" + file
        if digest(HERE.parent, path) != hub.get(path):
            raise ValueError("Hub file differs from the review snapshot: " + file)
    return data


def inspect(root, name, expected):
    result = {"project": name, "verified": 0, "changed": [], "unavailable": []}
    if root.is_symlink() or not root.is_dir():
        return {**result, "status": "unavailable"}
    for path, known in expected.items():
        try:
            current = digest(root, path)
        except (ValueError, OSError, RuntimeError):
            result["unavailable"].append(path)
            continue
        if current != known:
            result["changed"].append(path)
        else:
            result["verified"] += 1
    problem = result["changed"] or result["unavailable"]
    result["status"] = "review" if problem else "match"
    return result


def audit(roots, catalogue):
    rows = []
    seen = set()
    for root in roots:
        name = root.absolute().name
        if name not in catalogue:
            raise ValueError("Expected a public checkout with its repository name")
        if name in seen:
            raise ValueError("Select each checkout once")
        seen.add(name)
        rows.append(inspect(root, name, catalogue[name]["files"]))
    return {"projects": rows, "selected": len(rows),
            "matches": sum(r["status"] == "match" for r in rows),
            "scope": "Reviewed files only. This offline comparison cannot see later remote changes."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs="*", help="Named public checkout directories")
    parser.add_argument("--all", type=Path, metavar="PARENT", help="Check every public project below PARENT")
    parser.add_argument("--json", action="store_true", help="Print a machine-readable result")
    args = parser.parse_args()
    if bool(args.all) == bool(args.roots):
        parser.error("Give one or more checkout paths or a single --all PARENT")
    try:
        approved = baseline()
        roots = [args.all / name for name in approved] if args.all else args.roots
        report = audit(roots, approved)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for row in report["projects"]:
            print(f'{row["project"]}  {row["status"]}  ({row["verified"]} files matched)')
            for status in ("changed", "unavailable"):
                for name in row[status]:
                    print(f"  {status}  {name}")
        print(report["scope"])
    return int(report["matches"] != report["selected"])


if __name__ == "__main__":
    sys.exit(main())
