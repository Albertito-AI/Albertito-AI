"""Compare selected public checkouts with the reviewed files, without running their code."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys

HERE = Path(__file__).resolve().parent
MAX_BYTES = 262144


def digest(root, name):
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
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def baseline():
    data = json.loads((HERE / "reviewed.json").read_text(encoding="utf-8"))
    public = json.loads((HERE / "directory.json").read_text(encoding="utf-8"))
    if set(data) != {row["project"] for row in public}:
        raise ValueError("Project list and review snapshot differ")
    for row in public:
        item = data[row["project"]]
        for file, expected in row["hashes"].items():
            if item["files"].get("atlas_assist/" + file) != expected:
                raise ValueError("Connector and review snapshot disagree")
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
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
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
