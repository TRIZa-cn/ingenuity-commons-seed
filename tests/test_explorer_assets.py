"""Check the files that will actually be published, not just local render output."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest


class ExplorerAssets(unittest.TestCase):
    def test_split_explorer_snapshot(self):
        root = Path(__file__).resolve().parents[1]
        page = (root / "docs/explorer.html").read_text(encoding="utf-8")
        if 'fetch("atlas_data.json' not in page:
            self.assertIn("const ATLAS = {", page)
            return
        filename = "docs/atlas_data.json"
        if (root / ".git").exists():
            subprocess.run(["git", "ls-files", "--error-unmatch", filename],
                           cwd=root, check=True, capture_output=True)
        raw = (root / filename).read_bytes()
        self.assertIn("atlas_data.json?v=" + hashlib.sha256(raw).hexdigest()[:16], page)
        atlas = json.loads(raw)
        self.assertTrue(atlas["nodes"])
        self.assertTrue(atlas["edges"])
        self.assertIn("microGraphs", atlas)
