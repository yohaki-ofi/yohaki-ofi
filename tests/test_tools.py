import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import build


class ResourceTools(unittest.TestCase):
    def test_font_rebuild_requires_explicit_source_directories(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "tools").mkdir()
            script = root / "tools/fonts.py"
            script.write_text((build.ROOT / "tools/fonts.py").read_text(), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(script)], capture_output=True, text=True, cwd=root, check=False,
            )
            self.assertFalse((root / "fonts").exists())
        self.assertEqual(result.returncode, 2)
        self.assertIn("--google", result.stderr)
        self.assertIn("--maple", result.stderr)
