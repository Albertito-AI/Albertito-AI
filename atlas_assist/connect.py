"""Print one client configuration for explicitly selected public checkouts."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent


def configuration(roots):
    # No automatic directory scans or imports from a second checkout.
    audit = runpy.run_path(str(HERE / "audit.py"))
    records = audit["baseline"]()
    servers = {}

    def add(name, folder):
        if name in servers:
            raise ValueError("Duplicate checkout")
        servers[name] = {"command": sys.executable,
                         "args": ["-ISB", str(folder / "assist.py"), "serve"]}

    add("Albertito-AI", HERE)
    for path in roots:
        if path.is_symlink():
            raise ValueError("Expected a checkout directory, not a symlink")
        folder = path.resolve(strict=True) / "atlas_assist"
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Expected a trusted checkout with an atlas_assist directory")
        hashes = {}
        for filename in ("project.json", "assist.py", "domain.py"):
            data = audit["read_file"](folder, filename)
            hashes[filename] = hashlib.sha256(data).hexdigest()
            if filename == "project.json":
                name = json.loads(data.decode(), object_pairs_hook=audit["unique"])["project"]
        if not isinstance(name, str) or name not in records or any(
            records[name]["files"]["atlas_assist/" + file] != value
            for file, value in hashes.items()
        ):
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
