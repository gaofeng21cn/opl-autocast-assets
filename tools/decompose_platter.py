#!/usr/bin/env python3
"""Decompose separated alpha islands inside `composite_platter` cutouts into standalone `atomic_cutout` assets."""
from __future__ import annotations

import argparse, json, tempfile
from pathlib import Path
from typing import Any
import numpy as np
from PIL import Image
from scipy import ndimage
from pack_papercut_asset import PACK_ROOT, find_alpha_components, pack_from_spec


def inspect_splittable_platters(root: Path = PACK_ROOT, min_island_area: int = 9000) -> list[dict[str, Any]]:
    cat, rep = json.loads((root / "catalog.json").read_text(encoding="utf-8")), []
    for a in cat.get("assets") or []:
        if (p := root / a["payload_path"]).is_file() and len(cs := find_alpha_components(Image.open(p).convert("RGBA"), min_area=min_island_area)) >= 2:
            rep.append({"asset_id": a["asset_id"], "title_zh": (a.get("title") or {}).get("zh-CN") if isinstance(a.get("title"), dict) else str(a.get("title")), "island_count": len(cs), "islands": [{"index": i, "area_px": c["area"], "bbox": list(c["bbox"])} for i, c in enumerate(cs)]})
    return rep


def extract_island_to_atomic(*, root: Path, source_asset_id: str, island_index: int, new_asset_id: str, category: str, title_zh: str, title_en: str, visual_meaning: str, must_not_imply: str, tags: list[str]) -> dict[str, Any]:
    rec = next((a for a in (json.loads((root / "catalog.json").read_text(encoding="utf-8")).get("assets") or []) if a["asset_id"] == source_asset_id), None)
    if rec is None: raise KeyError(f"Source asset not found: {source_asset_id}")
    im = Image.open(root / rec["payload_path"]).convert("RGBA"); arr = np.array(im); lbl, _ = ndimage.label(arr[..., 3] > 24)
    comps = sorted(((int(np.count_nonzero(lbl[sl] == i)), i, sl) for i, sl in enumerate(ndimage.find_objects(lbl), 1) if sl and int(np.count_nonzero(lbl[sl] == i)) >= 3000), reverse=True)
    if not (0 <= island_index < len(comps)): raise IndexError(f"island_index {island_index} out of range ({len(comps)})")
    _, cid, (ys, xs) = comps[island_index]; mask = ndimage.binary_dilation(lbl == cid, iterations=2); arr[~mask] = 0; h, w = mask.shape
    iso = Image.fromarray(arr, "RGBA").crop((max(0, xs.start - 6), max(0, ys.start - 6), min(w, xs.stop + 6), min(h, ys.stop + 6)))
    with tempfile.TemporaryDirectory(prefix="decompose-platter-") as td:
        tp = Path(td) / f"{new_asset_id}.png"; iso.save(tp, format="PNG")
        return pack_from_spec({"mode": "atomic_cutout", "asset_id": new_asset_id, "source": str(tp), "category": category, "title": {"zh-CN": title_zh, "en-US": title_en}, "visual_meaning": visual_meaning, "must_not_imply": must_not_imply, "tags": tags}, Path(td), root=root)[0]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--root", type=Path, default=PACK_ROOT); ap.add_argument("--inspect-all", action="store_true")
    for k, d in (("--source-asset-id", ""), ("--new-asset-id", ""), ("--category", "archaeology_material_evidence"), ("--title-zh", ""), ("--title-en", ""), ("--visual-meaning", ""), ("--must-not-imply", ""), ("--tags", "papercut_theatre")): ap.add_argument(k, default=d)
    ap.add_argument("--island-index", type=int, default=0); a = ap.parse_args()
    if a.inspect_all: rep = inspect_splittable_platters(a.root.resolve()); print(json.dumps({"splittable_platter_count": len(rep), "items": rep}, ensure_ascii=False, indent=2)); return 0
    if not (a.source_asset_id and a.new_asset_id and a.title_zh and a.title_en): raise SystemExit("Provide --inspect-all OR (--source-asset-id, --new-asset-id, --title-zh, --title-en)")
    r = extract_island_to_atomic(root=a.root.resolve(), source_asset_id=a.source_asset_id, island_index=a.island_index, new_asset_id=a.new_asset_id, category=a.category, title_zh=a.title_zh, title_en=a.title_en, visual_meaning=a.visual_meaning or a.title_zh, must_not_imply=a.must_not_imply or "跨学科科普单主体立体剪纸示意", tags=[t.strip() for t in a.tags.split(",") if t.strip()])
    print(json.dumps({"ok": True, "extracted_atomic_asset": r["asset_id"], "sha256": r["sha256"]}, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
