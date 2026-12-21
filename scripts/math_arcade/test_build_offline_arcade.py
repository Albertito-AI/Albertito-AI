"""Run with python3 scripts/math_arcade/test_build_offline_arcade.py."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

BUILDER = Path(__file__).with_name("build_offline_arcade.py")
ARCADE = BUILDER.resolve().parents[2] / "site" / "math-arcade"


class OfflineArcadeTest(unittest.TestCase):
    def test_mirror_build(self):
        # Reuse the released licences as fixtures. Never overwrite the download.
        with TemporaryDirectory() as tmp, ZipFile(ARCADE / "offline/Maths_Arcade_Offline.zip") as release:
            root = Path(tmp)
            (root / "LICENSE").write_bytes(release.read("LICENSE-CODE.txt"))
            (root / "LICENSE-CONTENT.md").write_bytes(release.read("LICENSE-CONTENT.txt"))
            output = root / "test.zip"
            subprocess.run([sys.executable, BUILDER, "--arcade-dir", ARCADE,
                            "--math-repo", root, "--output", output], check=True)
            with ZipFile(output) as bundle:
                text = bundle.read("Maths_Arcade.html").decode()
                self.assertNotRegex(text, r'<link\b[^>]*stylesheet|ats-discover|ats-index')
                self.assertIn('src="data:text/javascript;', text)
                self.assertIn('url("data:font/woff2;', text)
                self.assertIn('src="data:image/webp;', text)
                self.assertNotRegex(text, r'<(?:script|img)\b[^>]*src="(?!data:)')
                for href in re.findall(r'<a\b[^>]*href="([^"]*)"', text):
                    if not href.startswith(("#", "https://")):
                        self.assertIn(href, bundle.namelist())
                for pdf in ("Maths_Arcade_Teaching_Guide.pdf", "Maths_Arcade_Player_Sheets.pdf"):
                    self.assertIn('href="' + pdf + '"', text)
                    self.assertEqual(bundle.read(pdf), (ARCADE / "teaching" / pdf).read_bytes())


if __name__ == "__main__":
    unittest.main()
