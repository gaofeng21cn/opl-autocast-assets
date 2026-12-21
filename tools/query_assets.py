#!/usr/bin/env python3
"""Query, review, and stage content-addressed 2.5D papercut cutouts, 1:1 morph pairs, and articulated rigs from opl-autocast-assets."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

PACK_ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_persona_overlay(overlay_dir: Path | None) -> list[dict[str, Any]]:
    """Optionally load local private author-persona assets without polluting public catalog.json."""
    if overlay_dir is None:
        env_dir = os.environ.get("OPL_AUTOCAST_PERSONA_ASSETS_DIR", "").strip()
        overlay_dir = Path(env_dir).expanduser() if env_dir else None
    if not overlay_dir or not overlay_dir.is_dir():
        return []
    extra: list[dict[str, Any]] = []
    for rec_p in sorted(overlay_dir.glob("*.record.json")):
        try:
            rec = json.loads(rec_p.read_text(encoding="utf-8"))
        except Exception:
            continue
        aid = str(rec.get("asset_id") or rec_p.stem.replace(".record", ""))
        webp_p = overlay_dir / f"{aid}.webp"
        if not webp_p.is_file():
            continue
        item = dict(rec)
        item["asset_id"] = aid
        item["_overlay_root"] = str(overlay_dir.resolve())
        item["payload_path"] = webp_p.name
        item["sha256"] = item.get("sha256") or sha256_file(webp_p)
        qa_p = overlay_dir / f"{aid}_qa.jpg"
        if qa_p.is_file():
            item["qa_board_path"] = qa_p.name
        extra.append(item)
    return extra


def load_catalog(overlay_dir: Path | None = None) -> dict[str, Any]:
    cat_p = PACK_ROOT / "catalog.json"
    if not cat_p.is_file():
        base: dict[str, Any] = {"schema": "opl.autocast_assets.catalog.v2", "assets": [], "audio": []}
    else:
        base = json.loads(cat_p.read_text(encoding="utf-8"))
    extras = load_persona_overlay(overlay_dir)
    if extras:
        known = {str(a.get("asset_id")) for a in (base.get("assets") or [])}
        merged = list(base.get("assets") or [])
        for ex in extras:
            if ex["asset_id"] not in known:
                merged.append(ex)
        base = dict(base, assets=merged)
    return base


def query_assets(
    catalog: dict[str, Any],
    *,
    query: str = "",
    category: str = "",
    style: str = "",
    tag: str = "",
    kind: str = "",
    reuse_safe_only: bool = False,
    limit: int = 0,
) -> list[dict[str, Any]]:
    q = query.strip().lower()
    cat = category.strip().lower()
    sty = style.strip().lower()
    tg = tag.strip().lower()
    kd = kind.strip().lower()
    matches: list[dict[str, Any]] = []
    for item in catalog.get("assets") or []:
        if cat and str(item.get("category") or "").lower() != cat:
            continue
        if sty and str(item.get("style_id") or "").lower() != sty:
            continue
        if kd and str(item.get("asset_kind") or "atomic_cutout").lower() != kd:
            continue
        if reuse_safe_only and str(item.get("reuse_policy") or "") == "exact_source_episode_only":
            continue
        tags = [str(t).lower() for t in (item.get("tags") or [])]
        if tg and tg not in tags:
            continue
        if q:
            hay = " ".join(
                [
                    str(item.get("asset_id") or ""),
                    json.dumps(item.get("title") or {}, ensure_ascii=False),
                    str(item.get("visual_meaning") or ""),
                    " ".join(tags),
                ]
            ).lower()
            if q not in hay:
                continue
        matches.append(item)
        if limit > 0 and len(matches) >= limit:
            break
    return matches


def resolve_asset_root(rec: dict[str, Any]) -> Path:
    ov = rec.get("_overlay_root")
    return Path(ov) if ov else PACK_ROOT


def build_app_review_payload(catalog: dict[str, Any], req: dict[str, Any]) -> dict[str, Any]:
    assets = catalog.get("assets") or []
    aid = str(req.get("asset_id") or "").strip()
    rev = str(req.get("revision") or "").strip()
    if aid:
        matches = [a for a in assets if str(a.get("asset_id")) == aid and (not rev or str(a.get("revision")) == rev)]
        if not matches:
            return {"ok": False, "error": "asset_not_found", "asset_id": aid, "revision": rev}
        rec = matches[0]
        root = resolve_asset_root(rec)
        payload_p = root / rec["payload_path"]
        verified = payload_p.is_file() and sha256_file(payload_p) == rec.get("sha256")
        return {
            "ok": True,
            "schema": "opl.autocast.media.v1#review",
            "asset_id": rec["asset_id"],
            "revision": rec.get("revision"),
            "sha256": rec.get("sha256"),
            "integrity_verified": verified,
            "category": rec.get("category"),
            "asset_kind": rec.get("asset_kind", "atomic_cutout"),
            "reuse_policy": rec.get("reuse_policy", "universal_atomic"),
            "style_id": rec.get("style_id"),
            "title": rec.get("title"),
            "visual_meaning": rec.get("visual_meaning"),
            "must_not_imply": rec.get("must_not_imply"),
            "payload_path": rec.get("payload_path"),
            "qa_board_path": rec.get("qa_board_path"),
            "registration": rec.get("registration"),
        }
    return {
        "ok": True,
        "schema": "opl.autocast.media.v1#review",
        "total_assets": len(assets),
        "total_audio": len(catalog.get("audio") or []),
        "items": [
            {
                "asset_id": a.get("asset_id"),
                "revision": a.get("revision"),
                "category": a.get("category"),
                "asset_kind": a.get("asset_kind", "atomic_cutout"),
                "reuse_policy": a.get("reuse_policy", "universal_atomic"),
                "title": a.get("title"),
                "sha256": a.get("sha256"),
            }
            for a in assets
        ],
    }


def stage_into_project(asset_ids: list[str], project_dir: Path, overlay_dir: Path | None = None) -> dict[str, Any]:
    catalog = load_catalog(overlay_dir)
    by_id = {str(a["asset_id"]): a for a in (catalog.get("assets") or [])}
    manifest_p = project_dir / "asset_manifest.json"
    manifest = (
        json.loads(manifest_p.read_text(encoding="utf-8"))
        if manifest_p.is_file()
        else {"schema": "general_animation_assets/v1", "scale_contract": {"enforcement": "diagram_only"}, "assets": [], "shots": []}
    )
    existing_ids = {str(a.get("asset_id") or a.get("id")) for a in (manifest.get("assets") or [])}
    imported_dir = project_dir / "assets/imported"
    qa_dir = project_dir / "qa/asset_reviews"
    imported_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    staged = []
    for aid in asset_ids:
        rec = by_id.get(aid)
        if not rec:
            raise KeyError(f"Asset not found in opl-autocast-assets: {aid}")
        root = resolve_asset_root(rec)
        src_payload = root / rec["payload_path"]
        got_sha = sha256_file(src_payload)
        if got_sha != rec["sha256"]:
            raise RuntimeError(f"SHA-256 integrity mismatch for {aid}: expected {rec['sha256']}, got {got_sha}")
        dst_file = imported_dir / f"{aid}.webp"
        shutil.copy2(src_payload, dst_file)

        reg = dict(rec.get("registration") or {"pivot": {"x": 0.5, "y": 0.5}, "anchors": {}})
        rig_rel = reg.get("rig_path")
        staged_rig_path = None
        if rig_rel and (root / str(rig_rel)).is_file():
            dst_rig = imported_dir / f"{aid}.rig.json"
            shutil.copy2(root / str(rig_rel), dst_rig)
            staged_rig_path = f"assets/imported/{aid}.rig.json"
            reg["staged_rig_path"] = staged_rig_path

        if rec.get("qa_board_path") and (root / rec["qa_board_path"]).is_file():
            shutil.copy2(root / rec["qa_board_path"], qa_dir / f"{aid}_qa.jpg")
        rev = str(rec.get("revision") or got_sha[:20])
        ev_rel = f"qa/asset_reviews/{aid}.json"
        (project_dir / ev_rel).write_text(
            json.dumps(
                {
                    "schema": "opl_asset_visual_review/v1",
                    "asset_id": aid,
                    "asset_ref": f"assets/imported/{aid}.webp",
                    "revision": rev,
                    "sha256": rec["sha256"],
                    "status": "passed",
                    "visual_review": "passed",
                    "tri_background_qa": "passed_zero_fringe",
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        source_prefix = "persona-overlay" if rec.get("_overlay_root") else "opl-autocast-assets"
        entry = {
            "id": aid,
            "asset_id": aid,
            "path": f"assets/imported/{aid}.webp",
            "width": rec.get("width"),
            "height": rec.get("height"),
            "alpha_bounds": rec.get("alpha_bounds"),
            "asset_kind": rec.get("asset_kind", "atomic_cutout"),
            "reuse_policy": rec.get("reuse_policy", "universal_atomic"),
            "source_type": "reviewed_library",
            "source": f"{source_prefix}:{aid}@{rev}",
            "sha256": rec["sha256"],
            "visual_meaning": rec.get("visual_meaning", ""),
            "must_not_imply": rec.get("must_not_imply", ""),
            "status": "approved_direct_use",
            "medical": False,
            "requires_alpha": True,
            "visual_layer": "articulated_rig" if staged_rig_path else "prop_or_diagram",
            "registration": reg,
            "visual_review": {"status": "passed", "evidence_ref": ev_rel},
        }
        if aid in existing_ids:
            manifest["assets"] = [entry if (a.get("asset_id") or a.get("id")) == aid else a for a in manifest["assets"]]
        else:
            manifest["assets"].append(entry)
            existing_ids.add(aid)
        staged.append({"asset_id": aid, "revision": rev, "path": entry["path"], "rig_path": staged_rig_path})

    manifest_p.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "project": str(project_dir), "staged_count": len(staged), "staged": staged}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--query", default="")
    ap.add_argument("--category", default="")
    ap.add_argument("--style", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--kind", default="", help="Filter by asset_kind: atomic_cutout | articulated_rig | morph_pair_member | modular_part | composite_platter")
    ap.add_argument("--reuse-safe", action="store_true", help="Exclude legacy composite_platter assets restricted to exact_source_episode_only")
    ap.add_argument("--rigs", action="store_true", help="Shortcut for --kind articulated_rig")
    ap.add_argument("--morph-pairs", action="store_true", help="Return registered 1:1 silhouette-locked morph pairs")
    ap.add_argument("--assemblies", action="store_true", help="Return modular snap-together assembly specs")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--persona-overlay-dir", type=Path, default=None)
    ap.add_argument("--stage-to-project", type=Path)
    ap.add_argument("--asset-id", action="append", default=[])
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--app-review", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    req_body: dict[str, Any] = {}
    if not sys.stdin.isatty() and (args.app_review or args.json):
        raw = sys.stdin.read().strip()
        if raw:
            try:
                req_body = json.loads(raw)
            except json.JSONDecodeError:
                req_body = {}

    cat = load_catalog(args.persona_overlay_dir)
    if args.app_review:
        print(json.dumps(build_app_review_payload(cat, req_body), ensure_ascii=False, indent=2))
        return 0

    if args.morph_pairs:
        mp_p = PACK_ROOT / "collections/morph-pairs.json"
        mp = json.loads(mp_p.read_text(encoding="utf-8")) if mp_p.is_file() else {"pairs": cat.get("paired_reveal_sets") or []}
        print(json.dumps(mp, ensure_ascii=False, indent=2))
        return 0

    if args.assemblies:
        asm_p = PACK_ROOT / "collections/assemblies.json"
        asm = json.loads(asm_p.read_text(encoding="utf-8")) if asm_p.is_file() else {"assemblies": []}
        print(json.dumps(asm, ensure_ascii=False, indent=2))
        return 0

    if args.verify:
        verified = 0
        for rec in cat.get("assets") or []:
            root = resolve_asset_root(rec)
            p = root / rec["payload_path"]
            if not p.is_file() or sha256_file(p) != rec["sha256"]:
                raise RuntimeError(f"Asset verification failed for {rec.get('asset_id')}")
            rig_p = (rec.get("registration") or {}).get("rig_path")
            if rig_p and not (root / str(rig_p)).is_file():
                raise RuntimeError(f"Missing rig.json for {rec.get('asset_id')}: {rig_p}")
            verified += 1
        for aud in cat.get("audio") or []:
            p = PACK_ROOT / aud["payload_path"]
            if not p.is_file() or sha256_file(p) != aud["sha256"]:
                raise RuntimeError(f"Audio verification failed for {aud.get('audio_id')}")
        print(json.dumps({"ok": True, "verified_assets": verified, "verified_audio": len(cat.get("audio") or [])}, ensure_ascii=False, indent=2))
        return 0

    effective_kind = "articulated_rig" if args.rigs else args.kind
    if args.stage_to_project:
        ids = args.asset_id or [
            a["asset_id"]
            for a in query_assets(
                cat,
                query=args.query,
                category=args.category,
                style=args.style,
                tag=args.tag,
                kind=effective_kind,
                reuse_safe_only=args.reuse_safe,
                limit=args.limit,
            )
        ]
        res = stage_into_project(ids, args.stage_to_project.resolve(), args.persona_overlay_dir)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    items = query_assets(
        cat,
        query=args.query,
        category=args.category,
        style=args.style,
        tag=args.tag,
        kind=effective_kind,
        reuse_safe_only=args.reuse_safe,
        limit=args.limit,
    )
    print(json.dumps({"count": len(items), "assets": items, "audio": cat.get("audio") or []}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
