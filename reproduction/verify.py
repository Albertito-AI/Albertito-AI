"""Validate a reading exercise without importing or executing its subject project."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
MAX = 2 ** 20
NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}")
PATH = re.compile(r"[a-zA-Z0-9_./-]{1,260}")


def unique(pairs):
    data = dict(pairs)
    if len(pairs) != len(data):
        raise ValueError("repeated field")
    return data


def valid_path(name):
    p = PurePosixPath(name)
    return (PATH.fullmatch(name) and name == p.as_posix() and p.parts
            and not p.is_absolute() and '..' not in p.parts and '.git' not in p.parts)


def load(path=HERE / "exercises.json"):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX + 1)
    if len(raw) > MAX:
        raise ValueError("exercise file too large")
    rows = json.loads(raw, object_pairs_hook=unique)
    if type(rows) is not list or not 1 <= len(rows) <= 1000:
        raise ValueError("invalid inventory")
    out, names = {}, set()
    for row in rows:
        name = row["repository"]
        if not NAME.fullmatch(name) or name.casefold() in names:
            raise ValueError("invalid or repeated repository")
        if not re.fullmatch(r"[a-f0-9]{40}", row["revision"]):
            raise ValueError("missing revision")
        ref = row["comparison"]
        for item in (row["title"], row["question"], row["answer"], row["limit"],
                     ref["task"], ref["comparator"], ref["metric"], ref["scope"]):
            if not isinstance(item, str) or not item.strip() or len(item) > 2000:
                raise ValueError("incomplete exercise")
        link = urlsplit(ref["url"])
        if link.scheme != "https" or not link.hostname or link.username is not None:
            raise ValueError("invalid reference URL")
        files = row["files"]
        if type(files) is not list or not 1 <= len(files) <= 32:
            raise ValueError("invalid source count")
        seen = set()
        for file in files:
            key = file["path"]
            if not valid_path(key) or key.casefold() in seen:
                raise ValueError("invalid or repeated source path")
            if not re.fullmatch(r"[a-f0-9]{64}", file["sha256"]):
                raise ValueError("invalid digest")
            if type(file["size"]) is not int or not 0 <= file["size"] <= MAX:
                raise ValueError("invalid size")
            seen.add(key.casefold())
        out[name] = row
        names.add(name.casefold())
    return out


def inspect_file(folder, item):
    """Read a bounded ordinary file. Refuse links at every level in a static checkout."""
    if not valid_path(item["path"]):
        raise ValueError("invalid source")
    file = Path(folder)
    if file.is_symlink() or not file.is_dir():
        return "unavailable"
    for part in PurePosixPath(item["path"]).parts:
        file = file / part
        if file.is_symlink() or getattr(file, 'is_junction', lambda: False)():
            return "unavailable"
    try:
        before = file.stat()
        if not stat.S_ISREG(before.st_mode):
            return "unavailable"
        if before.st_size != item["size"]:
            return "different"
        with file.open("rb") as source:
            data = source.read(MAX + 1)
            after = os.fstat(source.fileno())
        if (before.st_mtime_ns != after.st_mtime_ns or not os.path.samestat(before, after)
                or len(data) != before.st_size or len(data) > MAX):
            return "unavailable"
        return "match" if hashlib.sha256(data).hexdigest() == item["sha256"] else "different"
    except OSError:
        return "unavailable"


def check(row, folder):
    files = {f["path"]: inspect_file(folder, f) for f in row["files"]}
    return {"repository": row["repository"], "revision": row["revision"],
            "matched": all(v == "match" for v in files.values()), "files": files}


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--inventory", type=Path, default=HERE / "exercises.json")
    cli.add_argument("--json", action="store_true")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--project", help="exact repository name")
    mode.add_argument("--all", type=Path, dest="parent", help="parent of named static checkouts")
    cli.add_argument("--root", type=Path, help="one checkout, with --project")
    args = cli.parse_args(argv)
    try:
        records = load(args.inventory)
        if args.root and not args.project:
            cli.error("--root needs --project")
        if args.project and args.project not in records:
            cli.error("unknown project")
        if args.parent:
            data = [check(row, args.parent / n) for n, row in records.items()]
        elif args.project and args.root:
            data = [check(records[args.project], args.root)]
        else:
            if args.project:
                row = records[args.project]
                print(json.dumps(row, ensure_ascii=False, indent=2) if args.json else
                      row["question"] + "\n\n" + row["answer"] + "\n" + row["limit"])
            else:
                print(json.dumps(list(records)) if args.json else "\n".join(sorted(records)))
            return 0
        if args.json:
            print(json.dumps(data, sort_keys=True))
        else:
            for result in data:
                print(result["repository"], "matched" if result["matched"] else "review")
                for path, state in result["files"].items():
                    if state != "match":
                        print("  ", state, path)
        return int(any(not r["matched"] for r in data))
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        print("Cannot validate inventory", type(error).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
