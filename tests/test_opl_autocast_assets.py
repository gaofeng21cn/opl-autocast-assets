from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestOplAutocastAssets(unittest.TestCase):
    def test_verify_catalog_v2_and_zero_leaks(self) -> None:
        cp = subprocess.run(
            [sys.executable, str(ROOT / "tools/verify_catalog.py")],
            capture_output=True,
            text=True,
            check=True,
        )
        res = json.loads(cp.stdout)
        self.assertTrue(res["ok"])
        self.assertTrue(res.get("jsonschema_active"))
        self.assertGreaterEqual(res["verified_assets"], 500)
        self.assertGreaterEqual(res["verified_rigs"], 24)
        self.assertGreaterEqual(res["verified_morph_pairs"], 24)
        self.assertGreaterEqual(res["verified_assemblies"], 2)
        self.assertGreaterEqual(res["verified_audio"], 1)

    def test_cli_verify_and_v2_filters(self) -> None:
        cp = subprocess.run(
            [sys.executable, str(ROOT / "tools/query_assets.py"), "--verify"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertTrue(json.loads(cp.stdout)["ok"])

        safe_q = subprocess.run(
            [sys.executable, str(ROOT / "tools/query_assets.py"), "--reuse-safe", "--limit", "200"],
            capture_output=True,
            text=True,
            check=True,
        )
        safe_data = json.loads(safe_q.stdout)
        self.assertGreaterEqual(safe_data["count"], 100)
        for item in safe_data["assets"]:
            self.assertNotEqual(item["asset_kind"], "composite_platter")
            self.assertNotEqual(item["reuse_policy"], "exact_source_episode_only")

        rigs_q = subprocess.run(
            [sys.executable, str(ROOT / "tools/query_assets.py"), "--rigs"],
            capture_output=True,
            text=True,
            check=True,
        )
        rigs_data = json.loads(rigs_q.stdout)
        self.assertGreaterEqual(rigs_data["count"], 24)

        mp_q = subprocess.run(
            [sys.executable, str(ROOT / "tools/query_assets.py"), "--morph-pairs"],
            capture_output=True,
            text=True,
            check=True,
        )
        mp_data = json.loads(mp_q.stdout)
        self.assertGreaterEqual(len(mp_data["pairs"]), 24)

        asm_q = subprocess.run(
            [sys.executable, str(ROOT / "tools/query_assets.py"), "--assemblies"],
            capture_output=True,
            text=True,
            check=True,
        )
        asm_data = json.loads(asm_q.stdout)
        self.assertGreaterEqual(len(asm_data["assemblies"]), 2)

    def test_app_review_and_stage_rig_and_morph_to_project(self) -> None:
        rev = subprocess.run(
            [sys.executable, str(ROOT / "tools/query_assets.py"), "--app-review"],
            input=json.dumps({"asset_id": "zhang_heng_seismoscope_pendulum_rig_v1"}),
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
                    "zhang_heng_seismoscope_pendulum_rig_v1",
                    "--asset-id",
                    "lycurgus_dichroic_cup_emerald_front",
                    "--asset-id",
                    "lycurgus_dichroic_cup_ruby_backlit",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            sdata = json.loads(st.stdout)
            self.assertEqual(sdata["staged_count"], 3)
            self.assertTrue((proj / "assets/imported/zhang_heng_seismoscope_pendulum_rig_v1.webp").is_file())
            self.assertTrue((proj / "assets/imported/zhang_heng_seismoscope_pendulum_rig_v1.rig.json").is_file())
            manifest = json.loads((proj / "asset_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["assets"]), 3)

    def test_audit_episode_fitness_blocks_platter_bleed_and_plans_bespoke(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            nar_p = Path(td) / "narration.json"
            nar_p.write_text(
                json.dumps(
                    {
                        "series_id": "ancient_metallurgy_s01",
                        "episode_id": "01_goujian_sword_and_terracotta_stamps",
                        "title": "越王勾践双金属青铜剑与秦俑陶工指纹印记",
                        "beats": [
                            {"id": "b1", "title": "双金属复合铸剑脊与锋刃", "text": "春秋越王勾践剑采用高铜剑脊与高锡锋刃复合铸造，表面饰菱形暗格纹。"},
                            {"id": "b2", "title": "物勒工名质量追责体系", "text": "秦代陶俑与青铜兵器刻写工匠姓名与府库戳记，实现逐级质量追溯。"},
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            cp = subprocess.run(
                [sys.executable, str(ROOT / "tools/audit_episode_fitness.py"), "--narration", str(nar_p)],
                capture_output=True,
                text=True,
                check=True,
            )
            plan = json.loads(cp.stdout)
            self.assertEqual(plan["schema"], "opl.autocast.episode_asset_plan.v2")
            q_ids = [a["asset_id"] for a in plan["fitness_audit"]["qualified_assets"]]
            self.assertIn("goujian_bimetallic_diamond_bronze_sword", q_ids)
            for a in plan["fitness_audit"]["qualified_assets"]:
                self.assertNotEqual(a["asset_kind"], "composite_platter")
            self.assertGreaterEqual(plan["fitness_audit"]["qualified_reuse_count"], 4)

            novel_p = Path(td) / "novel_narration.json"
            novel_p.write_text(
                json.dumps(
                    {
                        "series_id": "astrobiology_extremophiles_s01",
                        "episode_id": "01_europa_subsurface_brine_methanogens",
                        "title": "木卫二冰下卤水海洋与产甲烷古菌羽流",
                        "beats": [
                            {"id": "b1", "title": "冰壳潮汐摩擦热泉", "text": "木星潮汐应力加热硅酸盐海底，驱动冰壳裂隙喷发含氢羽流。"},
                            {"id": "b2", "title": "无光化学自养代谢环", "text": "极端嗜压产甲烷古菌利用溶解氢与二氧化碳合成有机碳。"},
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            cp2 = subprocess.run(
                [sys.executable, str(ROOT / "tools/audit_episode_fitness.py"), "--narration", str(novel_p)],
                capture_output=True,
                text=True,
                check=True,
            )
            plan2 = json.loads(cp2.stdout)
            self.assertGreaterEqual(plan2["bespoke_to_create_count"], 1)

    def test_oss_packer_primitives_and_lossless_webp(self) -> None:
        from PIL import Image

        if str(ROOT / "tools") not in sys.path:
            sys.path.insert(0, str(ROOT / "tools"))
        import pack_papercut_asset as packer

        im1 = Image.new("RGBA", (72, 54), (24, 85, 73, 255))
        im2 = Image.new("RGBA", (54, 72), (200, 81, 60, 255))
        atlas, placements = packer.pack_sprite_atlas({"part_a": im1, "part_b": im2})
        self.assertEqual(set(placements.keys()), {"part_a", "part_b"})
        self.assertGreaterEqual(atlas.width, 54)
        with tempfile.TemporaryDirectory() as td:
            webp_p = Path(td) / "test.webp"
            digest = packer.encode_lossless_webp(im1, webp_p)
            self.assertEqual(len(digest), 64)
            self.assertTrue(webp_p.is_file())

    def test_standalone_package_store_bootstrap_and_atomic_stage(self) -> None:
        import os
        import shutil

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            pkg_dir = base / "packages" / "opl-autocast-assets" / "1.7.1"
            pkg_dir.mkdir(parents=True)
            for name in ("catalog.json", "opl-package.json", "tools", "collections", "schemas", "payloads", "qa", "entries"):
                shutil.copytree(ROOT / name, pkg_dir / name) if (ROOT / name).is_dir() else shutil.copy2(ROOT / name, pkg_dir / name)
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "OPL_AUTOCAST_RUNTIME_DIR")}
            cp = subprocess.run(
                [sys.executable, "tools/query_assets.py", "--app-review"],
                cwd=pkg_dir,
                env=env,
                input="{}",
                capture_output=True,
                text=True,
                check=True,
            )
            data = json.loads(cp.stdout)
            self.assertTrue(data["ok"])
            self.assertGreater(data["total_assets"], 0)

            cat = json.loads((pkg_dir / "catalog.json").read_text(encoding="utf-8"))
            aid = cat["assets"][0]["asset_id"]
            proj = base / "proj"
            proj.mkdir()
            cp_stage = subprocess.run(
                [sys.executable, "tools/query_assets.py", "--asset-id", aid, "--stage-to-project", str(proj)],
                cwd=pkg_dir,
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            staged = json.loads(cp_stage.stdout)
            self.assertTrue(staged["ok"])
            self.assertEqual(staged["staged_count"], 1)
            self.assertTrue((proj / "asset_manifest.json").is_file())
            self.assertTrue((proj / "qa" / "asset_reviews" / f"{aid}.json").is_file())
            self.assertEqual(list(proj.rglob("*.tmp")), [])

    def test_contract_verifier_allows_additive_upstream_and_blocks_breaking_drift(self) -> None:
        import os

        if str(ROOT / "tools") not in sys.path:
            sys.path.insert(0, str(ROOT / "tools"))
        import _kit

        with tempfile.TemporaryDirectory() as td:
            fake_up = Path(td) / "runtime"
            (fake_up / "asset_kit").mkdir(parents=True)
            vendor_src = (ROOT / "tools/_vendor/asset_kit/tooling.py").read_text(encoding="utf-8")

            (fake_up / "asset_kit/tooling.py").write_text(
                vendor_src + "\n\ndef upstream_only_future_helper(x: int = 1) -> int:\n    return x\n",
                encoding="utf-8",
            )
            rep_ok = _kit.verify_runtime_contract(fake_up)
            self.assertTrue(rep_ok["ok"], rep_ok)
            self.assertFalse(rep_ok["byte_identical"])

            broken_src = vendor_src.replace(
                "def sha256_file(path: Path) -> str:",
                "def sha256_file(path: Path, mandatory_salt: str) -> str:",
            )
            (fake_up / "asset_kit/tooling.py").write_text(broken_src, encoding="utf-8")
            rep_bad = _kit.verify_runtime_contract(fake_up)
            self.assertFalse(rep_bad["ok"])
            self.assertIn("upstream_added_required_param:sha256_file:mandatory_salt", rep_bad["errors"])

        cp_force = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys; sys.path.insert(0, 'tools'); import _kit, asset_kit.tooling as t; print(t.__file__)",
            ],
            cwd=ROOT,
            env={**os.environ, "OPL_AUTOCAST_FORCE_VENDOR": "1"},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("_vendor", cp_force.stdout)


if __name__ == "__main__":
    unittest.main()
