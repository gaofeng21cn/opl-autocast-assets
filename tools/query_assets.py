#!/usr/bin/env python3
"""Thin wrapper over `asset_kit.tooling.query_assets_core` plus rig/morph/assembly views and staging."""
from __future__ import annotations

import argparse, json, shutil, sys
from pathlib import Path
from typing import Any

PACK_ROOT = Path(__file__).resolve().parents[1]
for _rt in (PACK_ROOT / ".ci-deps/opl-autocast/runtime", PACK_ROOT.parent / "opl-autocast/runtime"):
    if _rt.is_dir() and str(_rt) not in sys.path: sys.path.insert(0, str(_rt))
from asset_kit.tooling import query_assets_core, sha256_file  # noqa: E402


def stage_into_project(asset_ids: list[str], project_dir: Path, overlay_dir: Path | None = None) -> dict[str, Any]:
    by_id = {str(a["asset_id"]): a for a in query_assets_core(PACK_ROOT, overlay_dir=overlay_dir)["assets"]}
    mp = project_dir / "asset_manifest.json"; manifest = json.loads(mp.read_text(encoding="utf-8")) if mp.is_file() else {"schema": "general_animation_assets/v1", "scale_contract": {"enforcement": "diagram_only"}, "assets": [], "shots": []}
    seen = {str(a.get("asset_id") or a.get("id")) for a in manifest.get("assets") or []}; imp, qa = project_dir / "assets/imported", project_dir / "qa/asset_reviews"
    imp.mkdir(parents=True, exist_ok=True); qa.mkdir(parents=True, exist_ok=True); staged = []
    for aid in asset_ids:
        if not (rec := by_id.get(aid)): raise KeyError(f"Asset not found in opl-autocast-assets: {aid}")
        root = Path(rec["_overlay_root"]) if rec.get("_overlay_root") else PACK_ROOT; src = root / rec["payload_path"]; got = sha256_file(src)
        if got != rec["sha256"]: raise RuntimeError(f"SHA-256 mismatch for {aid}")
        shutil.copy2(src, imp / f"{aid}.webp"); reg = dict(rec.get("registration") or {"pivot": {"x": 0.5, "y": 0.5}, "anchors": {}}); srig = None
        if reg.get("rig_path") and (root / str(reg["rig_path"])).is_file():
            shutil.copy2(root / str(reg["rig_path"]), imp / f"{aid}.rig.json"); srig = reg["staged_rig_path"] = f"assets/imported/{aid}.rig.json"
        if rec.get("qa_board_path") and (root / rec["qa_board_path"]).is_file(): shutil.copy2(root / rec["qa_board_path"], qa / f"{aid}_qa.jpg")
        rev, ev_rel = str(rec.get("revision") or got[:20]), f"qa/asset_reviews/{aid}.json"
        (project_dir / ev_rel).write_text(json.dumps({"schema": "opl_asset_visual_review/v1", "asset_id": aid, "asset_ref": f"assets/imported/{aid}.webp", "revision": rev, "sha256": rec["sha256"], "status": "passed", "visual_review": "passed", "tri_background_qa": "passed_zero_fringe"}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        entry = {"id": aid, "asset_id": aid, "path": f"assets/imported/{aid}.webp", "width": rec.get("width"), "height": rec.get("height"), "alpha_bounds": rec.get("alpha_bounds"), "asset_kind": rec.get("asset_kind", "atomic_cutout"), "reuse_policy": rec.get("reuse_policy", "universal_atomic"), "source_type": "reviewed_library", "source": f"{'persona-overlay' if rec.get('_overlay_root') else 'opl-autocast-assets'}:{aid}@{rev}", "sha256": rec["sha256"], "visual_meaning": rec.get("visual_meaning", ""), "must_not_imply": rec.get("must_not_imply", ""), "status": "approved_direct_use", "medical": False, "requires_alpha": True, "visual_layer": "articulated_rig" if srig else "prop_or_diagram", "registration": reg, "visual_review": {"status": "passed", "evidence_ref": ev_rel}}
        manifest["assets"] = ([entry if (a.get("asset_id") or a.get("id")) == aid else a for a in manifest["assets"]] if aid in seen else manifest["assets"] + [entry]); seen.add(aid)
        staged.append({"asset_id": aid, "revision": rev, "path": entry["path"], "rig_path": srig})
    mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"); return {"ok": True, "project": str(project_dir), "staged_count": len(staged), "staged": staged}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    for f in ("--query", "--category", "--style", "--tag", "--kind"): ap.add_argument(f, default="")
    for f in ("--reuse-safe", "--rigs", "--morph-pairs", "--assemblies", "--verify", "--app-review", "--json"): ap.add_argument(f, action="store_true")
    ap.add_argument("--limit", type=int, default=0); ap.add_argument("--persona-overlay-dir", type=Path, default=None); ap.add_argument("--stage-to-project", type=Path); ap.add_argument("--asset-id", action="append", default=[])
    a = ap.parse_args(); req = {}
    if not sys.stdin.isatty() and (a.app_review or a.json) and (raw := sys.stdin.read().strip()):
        try: req = json.loads(raw)
        except json.JSONDecodeError: req = {}
    if a.app_review: print(json.dumps(query_assets_core(PACK_ROOT, app_review=True, request=req, overlay_dir=a.persona_overlay_dir), ensure_ascii=False, indent=2)); return 0
    if a.verify: res = query_assets_core(PACK_ROOT, verify=True); print(json.dumps(res, ensure_ascii=False, indent=2)); return 0 if res.get("ok") else 2
    if a.morph_pairs or a.assemblies:
        p = PACK_ROOT / ("collections/morph-pairs.json" if a.morph_pairs else "collections/assemblies.json")
        print(json.dumps(json.loads(p.read_text(encoding="utf-8")) if p.is_file() else ({"pairs": []} if a.morph_pairs else {"assemblies": []}), ensure_ascii=False, indent=2)); return 0
    res = query_assets_core(PACK_ROOT, query=a.query, category=a.category, style=a.style, tag=a.tag, kind="articulated_rig" if a.rigs else a.kind, reuse_safe_only=a.reuse_safe, limit=a.limit, overlay_dir=a.persona_overlay_dir)
    if a.stage_to_project: print(json.dumps(stage_into_project(a.asset_id or [x["asset_id"] for x in res["assets"]], a.stage_to_project.resolve(), a.persona_overlay_dir), ensure_ascii=False, indent=2)); return 0
    print(json.dumps({"count": res["count"], "assets": res["assets"], "audio": res.get("audio") or []}, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
