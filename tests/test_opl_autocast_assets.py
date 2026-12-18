from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestOplAutocastAssets(unittest.TestCase):
    def test_verify_catalog_and_zero_leaks(self) -> None:
        cp = subprocess.run(
            [sys.executable, str(ROOT / "tools/verify_catalog.py")],
            capture_output=True,
            text=True,
            check=True,
        )
        res = json.loads(cp.stdout)
        self.assertTrue(res["ok"])
        self.assertGreaterEqual(res["verified_assets"], 46)
        self.assertGreaterEqual(res["verified_audio"], 1)

    def test_cli_verify_and_query(self) -> None:
        cp = subprocess.run(
            [sys.executable, str(ROOT / "tools/query_assets.py"), "--verify"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertTrue(json.loads(cp.stdout)["ok"])

        q = subprocess.run(
            [sys.executable, str(ROOT / "tools/query_assets.py"), "--query", "pithos"],
            capture_output=True,
            text=True,
            check=True,
        )
        qdata = json.loads(q.stdout)
        self.assertGreaterEqual(qdata["count"], 2)

    def test_app_review_and_stage_to_project(self) -> None:
        rev = subprocess.run(
            [sys.executable, str(ROOT / "tools/query_assets.py"), "--app-review"],
            input=json.dumps({"asset_id": "pandora_pithos_closed"}),
            capture_output=True,
            text=True,
            check=True,
        )
        rdata = json.loads(rev.stdout)
        self.assertTrue(rdata["ok"])
        self.assertTrue(rdata["integrity_verified"])

        with tempfile.TemporaryDirectory() as td:
            proj = Path(td)
            st = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools/query_assets.py"),
                    "--stage-to-project",
                    str(proj),
                    "--asset-id",
                    "pandora_pithos_closed",
                    "--asset-id",
                    "pandora_pithos_hope",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            sdata = json.loads(st.stdout)
            self.assertEqual(sdata["staged_count"], 2)
            self.assertTrue((proj / "assets/imported/pandora_pithos_closed.webp").is_file())
            manifest = json.loads((proj / "asset_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["assets"]), 2)


if __name__ == "__main__":
    unittest.main()
