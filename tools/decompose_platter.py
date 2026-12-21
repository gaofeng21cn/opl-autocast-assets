#!/usr/bin/env python3
"""Decompose physically separated alpha islands inside legacy `composite_platter` cutouts into clean `atomic_cutout` assets.

Usage:
  # Dry-run inspect all splittable multi-island platters in opl-autocast-assets
  python3 tools/decompose_platter.py --inspect-all

  # Extract a specific island index (0-based by area) into a standalone atomic_cutout
  python3 tools/decompose_platter.py \
    --source-asset-id linear_b_clay_tablet_seal \
    --island-index 0 \
    --new-asset-id mycenaean_linear_b_clay_tablet_atomic \
    --category linguistics_epigraphy \
    --title-zh "迈锡尼线形文字B考古泥板" \
    --title-en "Mycenaean Linear B Inscribed Clay Tablet" \
    --visual-meaning "青铜时代晚期迈锡尼宫廷行政记账线形文字B泥板单主体剪纸" \
    --must-not-imply "古文字通识剪纸示意，非单块馆藏原碑三维扫描" \
    --tags linear_b,mycenaean,clay_tablet,epigraphy,papercut_theatre
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from pack_papercut_asset import PACK_ROOT, find_alpha_components, pack_from_spec


def inspect_splittable_platters(root: Path = PACK_ROOT, min_island_area: int = 9000) -> list[dict[str, Any]]:
    cat = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    report: list[dict[str, Any]] = []
    for a in cat.get("assets") or []:
        p = root / a["payload_path"]
        if not p.is_file():
            continue
        im = Image.open(p).convert("RGBA")
        comps = find_alpha_components(im, min_area=min_island_area)
        if len(comps) >= 2:
            report.append({
                "asset_id": a["asset_id"],
                "title_zh": (a.get("title") or {}).get("zh-CN") if isinstance(a.get("title"), dict) else str(a.get("title")),
                "island_count": len(comps),
                "islands": [
                    {"index": idx, "area_px": c["area"], "bbox": list(c["bbox"])}
                    for idx, c in enumerate(comps)
                ],
            })
    return report


def extract_island_to_atomic(
    *,
    root: Path,
    source_asset_id: str,
    island_index: int,
    new_asset_id: str,
    category: str,
    title_zh: str,
    title_en: str,
    visual_meaning: str,
    must_not_imply: str,
    tags: list[str],
) -> dict[str, Any]:
    cat = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    rec = next((a for a in (cat.get("assets") or []) if a["asset_id"] == source_asset_id), None)
    if rec is None:
        raise KeyError(f"Source asset not found: {source_asset_id}")
    im = Image.open(root / rec["payload_path"]).convert("RGBA")
    comps = find_alpha_components(im, min_area=3000)
    if not (0 <= island_index < len(comps)):
        raise IndexError(f"island_index {island_index} out of range (found {len(comps)} islands in {source_asset_id})")

    comp = comps[island_index]
    x0, y0, x1, y1 = comp["bbox"]
    arr = np.array(im)
    keep = np.zeros(arr.shape[:2], dtype=bool)
    keep[y0:y1, x0:x1] = comp["mask"]
    # 2px soft edge dilation
    dil = keep.copy()
    h, w = dil.shape
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            sy0, sy1 = max(0, -dy), min(h, h - dy)
            sx0, sx1 = max(0, -dx), min(w, w - dx)
            dy0, dx0 = max(0, dy), max(0, dx)
            dil[dy0 : dy0 + (sy1 - sy0), dx0 : dx0 + (sx1 - sx0)] |= keep[sy0:sy1, sx0:sx1]
    arr[~dil] = 0
    isolated = Image.fromarray(arr, "RGBA").crop((max(0, x0 - 6), max(0, y0 - 6), min(w, x1 + 6), min(h, y1 + 6)))

    with tempfile.TemporaryDirectory(prefix="decompose-platter-") as td:
        tmp_png = Path(td) / f"{new_asset_id}.png"
        isolated.save(tmp_png, format="PNG")
        spec = {
            "mode": "atomic_cutout",
            "asset_id": new_asset_id,
            "source": str(tmp_png),
            "category": category,
            "title": {"zh-CN": title_zh, "en-US": title_en},
            "visual_meaning": visual_meaning,
            "must_not_imply": must_not_imply,
            "tags": tags,
            "reject_multi_platter": True,
        }
        packed = pack_from_spec(spec, Path(td), root=root)
        return packed[0]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=PACK_ROOT)
    ap.add_argument("--inspect-all", action="store_true")
    ap.add_argument("--source-asset-id", default="")
    ap.add_argument("--island-index", type=int, default=0)
    ap.add_argument("--new-asset-id", default="")
    ap.add_argument("--category", default="archaeology_material_evidence")
    ap.add_argument("--title-zh", default="")
    ap.add_argument("--title-en", default="")
    ap.add_argument("--visual-meaning", default="")
    ap.add_argument("--must-not-imply", default="")
    ap.add_argument("--tags", default="papercut_theatre")
    args = ap.parse_args()

    if args.inspect_all:
        rep = inspect_splittable_platters(args.root.resolve())
        print(json.dumps({"splittable_platter_count": len(rep), "items": rep}, ensure_ascii=False, indent=2))
        return 0

    if not (args.source_asset_id and args.new_asset_id and args.title_zh and args.title_en):
        raise SystemExit("Provide --inspect-all OR (--source-asset-id, --new-asset-id, --title-zh, --title-en)")

    rec = extract_island_to_atomic(
        root=args.root.resolve(),
        source_asset_id=args.source_asset_id,
        island_index=args.island_index,
        new_asset_id=args.new_asset_id,
        category=args.category,
        title_zh=args.title_zh,
        title_en=args.title_en,
        visual_meaning=args.visual_meaning or args.title_zh,
        must_not_imply=args.must_not_imply or "跨学科科普单主体立体剪纸示意",
        tags=[t.strip() for t in args.tags.split(",") if t.strip()],
    )
    print(json.dumps({"ok": True, "extracted_atomic_asset": rec["asset_id"], "sha256": rec["sha256"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
