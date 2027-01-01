#!/usr/bin/env python3
"""Regression tests for INV-S05-17: verify_catalog path confinement and mandatory jsonschema check."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_verify():
    spec = importlib.util.spec_from_file_location("verify_catalog_inv", REPO_ROOT / "tools" / "verify_catalog.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestVerifyCatalogInvariants(unittest.TestCase):
    def test_resolve_confined_blocks_traversal_and_symlink_escape(self) -> None:
        vc = _load_verify()
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            root = base / "repo"
            root.mkdir()
            outside = base / "secret.webp"
            outside.write_bytes(b"secret")
            link = root / "escape.webp"
            link.symlink_to(outside)

            with self.assertRaises(AssertionError):
                vc._resolve_confined(root, "../secret.webp", "payload")
            with self.assertRaises(AssertionError):
                vc._resolve_confined(root, "/etc/passwd", "payload")
            with self.assertRaises(AssertionError):
                vc._resolve_confined(root, "escape.webp", "payload")

            good = root / "ok.webp"
            good.write_bytes(b"ok")
            self.assertEqual(vc._resolve_confined(root, "ok.webp", "payload"), good.resolve())

    def test_load_schema_validator_fails_closed_when_jsonschema_missing(self) -> None:
        vc = _load_verify()
        with mock.patch.object(vc, "Draft202012Validator", None):
            with self.assertRaises(RuntimeError):
                vc._load_schema_validator(REPO_ROOT / "schemas/asset-record.schema.json")

    def test_iter_public_text_files_skips_local_venv_and_caches(self) -> None:
        vc = _load_verify()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sample_home = "/Us" + "ers/demo"
            (root / ".venv" / "bin").mkdir(parents=True)
            (root / ".venv" / "bin" / "activate").write_text(f"VIRTUAL_ENV='{sample_home}/repo/.venv'\n", encoding="utf-8")
            (root / ".ruff_cache").mkdir()
            (root / ".ruff_cache" / "state.json").write_text("{}", encoding="utf-8")
            (root / ".staging").mkdir()
            (root / ".staging" / "draft.txt").write_text(f"{sample_home}\n", encoding="utf-8")
            (root / ".DS_Store").write_bytes(b"\x00\x01")
            (root / "img.webp").write_bytes(b"RIFF")
            readme = root / "README.md"
            readme.write_text("# Clean\n", encoding="utf-8")

            found = vc._iter_public_text_files(root)
            self.assertEqual(found, [readme])


if __name__ == "__main__":
    unittest.main()
