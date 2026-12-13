"""Print one client configuration for explicitly selected public checkouts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def configuration(roots):
    # No automatic directory scans or imports from a second checkout.
    rows = json.loads((HERE / "directory.json").read_text(encoding="utf-8"))
    pinned = {r["project"]: r["hashes"] for r in rows if r["hashes"]}
    servers = {}

    def add(name, folder):
        if name in servers:
            raise ValueError("Duplicate checkout")
        servers[name] = {"command": sys.executable,
                         "args": ["-ISB", str(folder / "assist.py"), "serve"]}

    add("Albertito-AI", HERE)
    for path in roots:
        folder = path.resolve(strict=True) / "atlas_assist"
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Expected a trusted checkout with an atlas_assist directory")
        hashes = {}
        for filename in ("project.json", "assist.py", "domain.py"):
            file = folder / filename
            if file.is_symlink() or not file.is_file() or file.stat().st_size > 262144:
                raise ValueError("Expected regular companion files")
            data = file.read_bytes().replace(b"\r\n", b"\n")
            hashes[filename] = hashlib.sha256(data).hexdigest()
            if filename == "project.json":
                name = json.loads(data.decode("utf-8"))["project"]
        if not isinstance(name, str) or pinned.get(name) != hashes:
            raise ValueError("Unrecognised checkout or changed companion. Review the versions first.")
        add(name, folder)
    return {"mcpServers": servers}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, nargs="*")
    try:
        print(json.dumps(configuration(parser.parse_args().checkout), indent=2))
    except (OSError, KeyError, ValueError, TypeError, RecursionError, RuntimeError) as exc:
        parser.error(str(exc))
