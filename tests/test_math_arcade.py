"""Keep the public games and the standalone classroom edition in step."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
ARCADE = ROOT / "site" / "math-arcade"
TOOLS = ROOT / "scripts" / "math_arcade"


class MathsArcadeTests(unittest.TestCase):
    def test_game_engines(self):
        subprocess.run(
            ["node", "--test", TOOLS / "core.test.mjs"],
            cwd=ROOT,
            check=True,
            timeout=60,
        )

    def test_classroom_edition(self):
        # The canonical site and the GitHub mirror have different navigation.
        # Compare the actual embedded module tree, independent of that markup.
        def modules(archive):
            page = archive.read("Maths_Arcade.html")
            urls = re.findall(rb'<script\b[^>]*\bsrc="(data:text/javascript;base64,[^"]+)"', page)
            self.assertTrue(urls, "No embedded arcade code in the download")
            return urls

        release = ARCADE / "offline" / "Maths_Arcade_Offline.zip"
        with ZipFile(release) as shipped, tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "LICENSE").write_bytes(shipped.read("LICENSE-CODE.txt"))
            (root / "LICENSE-CONTENT.md").write_bytes(shipped.read("LICENSE-CONTENT.txt"))
            rebuilt = root / "rebuilt.zip"
            subprocess.run(
                [sys.executable, TOOLS / "build_offline_arcade.py",
                 "--arcade-dir", ARCADE, "--math-repo", root, "--output", rebuilt],
                cwd=ROOT,
                check=True,
                timeout=60,
            )
            with ZipFile(rebuilt) as fresh:
                self.assertEqual(sorted(shipped.namelist()), sorted(fresh.namelist()))
                self.assertTrue(
                    modules(shipped) == modules(fresh),
                    "The classroom download contains different JavaScript. Rebuild it before release.",
                )
                for name in fresh.namelist():
                    if name.endswith(".pdf") or name.startswith("LICENSE-"):
                        self.assertTrue(shipped.read(name) == fresh.read(name), name)


if __name__ == "__main__":
    unittest.main()
