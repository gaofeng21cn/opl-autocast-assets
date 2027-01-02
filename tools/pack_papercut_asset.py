#!/usr/bin/env python3
"""Thin wrapper over `asset_kit.tooling` for packing public `opl-autocast-assets` entries."""
from __future__ import annotations

import argparse, json, re, shutil, sys, tempfile
from pathlib import Path
from typing import Any
import numpy as np
from PIL import Image

PACK_ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_ID_PREFIXES = ("host_persona_", "private_author_", "papercut_fullbody")
for _rt in (PACK_ROOT / ".ci-deps/opl-autocast/runtime", PACK_ROOT.parent / "opl-autocast/runtime"):
    if _rt.is_dir() and str(_rt) not in sys.path: sys.path.insert(0, str(_rt))
from asset_kit.tooling import (  # noqa: E402
    atomic_write_json, encode_lossless_webp as _encode_webp, extract_foreground_rgba,
    find_alpha_components, normalize_cutout_canvas as _norm_canvas, pack_sprite_atlas,
    render_rig_pose_sheet as render_articulated_rig_pose_sheet, render_tri_background_qa_board,
)

encode_lossless_webp = lambda im, out_webp: str(_encode_webp(im, out_webp)["sha256"])
def _validate_public_safety(asset_id: str, meta_blob: str) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", asset_id): raise ValueError(f"Invalid asset_id: {asset_id}")
    if any(tok in (asset_id + " " + meta_blob).lower() for tok in FORBIDDEN_ID_PREFIXES): raise ValueError(f"Forbidden private persona token in {asset_id}")


def upsert_catalog_record(root: Path, rec: dict[str, Any], *, rig_doc: dict[str, Any] | None = None, morph_pair_entry: dict[str, Any] | None = None) -> dict[str, Any]:
    aid, rev = rec["asset_id"], rec["revision"]; edir = root / "entries" / aid / rev; edir.mkdir(parents=True, exist_ok=True)
    if rig_doc is not None:
        rrel = f"entries/{aid}/{rev}/rig.json"; atomic_write_json(root / rrel, rig_doc); rec.setdefault("registration", {})["rig_path"] = rrel
    atomic_write_json(edir / "record.json", rec); cat_p = root / "catalog.json"; cat = json.loads(cat_p.read_text(encoding="utf-8"))
    cat["assets"] = [a for a in (cat.get("assets") or []) if a.get("asset_id") != aid] + [rec]
    def _upsert(rel: str, key: str, id_k: str, entry: dict[str, Any], hdr: dict[str, Any]) -> None:
        p = root / rel; d = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else hdr
        d[key] = [x for x in d.get(key, []) if x.get(id_k) != entry[id_k]] + [entry]; atomic_write_json(p, d)
    if morph_pair_entry is not None:
        cat["paired_reveal_sets"] = [p for p in (cat.get("paired_reveal_sets") or []) if p.get("pair_id") != morph_pair_entry["pair_id"]] + [morph_pair_entry]
        _upsert("collections/morph-pairs.json", "pairs", "pair_id", morph_pair_entry, {"schema": "opl.autocast_assets.morph_pairs.v1", "pairs": []})
    if rig_doc is not None:
        rs = {"rig_id": rig_doc["rig_id"], "rig_family": rig_doc["rig_family"], "atlas_asset_id": aid, "revision": rev, "rig_path": f"entries/{aid}/{rev}/rig.json", "pose_board_path": rec.get("registration", {}).get("pose_board_path"), "part_count": len(rig_doc["parts"]), "node_count": len(rig_doc["nodes"]), "title": rec["title"], "category": rec["category"], "tags": rec["tags"]}
        _upsert("collections/rigs.json", "rigs", "rig_id", rs, {"schema": "opl.autocast_assets.rigs_index.v1", "rigs": []})
    if (cp := root / "collections/curation.json").is_file():
        cd = json.loads(cp.read_text(encoding="utf-8")); cd.setdefault("assets", {})[aid] = {"asset_kind": rec["asset_kind"], "reuse_policy": rec["reuse_policy"], "status": rec["status"], "revision": rev}
        if "summary" in cd:
            by_k: dict[str, int] = {}
            for m in cd["assets"].values(): by_k[m.get("asset_kind", "atomic_cutout")] = by_k.get(m.get("asset_kind", "atomic_cutout"), 0) + 1
            cd["summary"] = {"total_assets": len(cd["assets"]), "by_asset_kind": by_k}
        atomic_write_json(cp, cd)
    atomic_write_json(cat_p, cat); return rec


def _store_asset(root: Path, im: Image.Image, aid: str, cat: str, kind: str, policy: str, meta: dict[str, Any], reg: dict[str, Any], *, rig_doc: dict[str, Any] | None = None, pair_entry: dict[str, Any] | None = None) -> dict[str, Any]:
    _validate_public_safety(aid, json.dumps(meta, ensure_ascii=False))
    with tempfile.NamedTemporaryFile(suffix=".webp", delete=False) as tf: tmp = Path(tf.name)
    digest = encode_lossless_webp(im, tmp); dst = root / "payloads" / f"{digest}.webp"; dst.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(tmp), str(dst))
    qa_rel = f"qa/boards/{aid}_qa.jpg"; render_tri_background_qa_board(aid, im, digest, root / qa_rel)
    ys, xs = np.where(np.array(im)[..., 3] >= 25); bounds = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else [0, 0, im.width, im.height]
    reg = {**reg, "anchors": reg.get("anchors") or {"ground": {"x": 0.5, "y": round(bounds[3] / im.height, 3)}, "top": {"x": 0.5, "y": round(bounds[1] / im.height, 3)}}}
    rec = {"asset_id": aid, "revision": digest[:20], "sha256": digest, "size_bytes": dst.stat().st_size, "width": im.width, "height": im.height, "alpha_bounds": bounds, "format": "image/webp", "lossless": True, "style_id": "papercut_theatre", "category": cat, "asset_kind": kind, "reuse_policy": policy, "title": meta["title"], "visual_meaning": meta["visual_meaning"], "must_not_imply": meta["must_not_imply"], "tags": meta["tags"], "registration": reg, "payload_path": f"payloads/{digest}.webp", "qa_board_path": qa_rel, "status": "approved_direct_use", "license": meta.get("license", "Apache-2.0")}
    return upsert_catalog_record(root, rec, rig_doc=rig_doc, morph_pair_entry=pair_entry)


def _crop_to_canvas(im: Image.Image, box: tuple[int, int, int, int] | None, csz: int, pad: int = 26) -> Image.Image:
    if box is None: return _norm_canvas(im, canvas_size=csz, pad=pad)
    crop = im.crop(box); avail = max(16, csz - 2 * pad); sc = min(avail / max(1, crop.width), avail / max(1, crop.height))
    nw, nh = max(1, int(round(crop.width * sc))), max(1, int(round(crop.height * sc)))
    out = Image.new("RGBA", (csz, csz), (0, 0, 0, 0)); rs = crop.resize((nw, nh), Image.Resampling.LANCZOS); out.paste(rs, ((csz - nw) // 2, (csz - nh) // 2), rs); return out


def pack_from_spec(spec: dict[str, Any], base_dir: Path, root: Path = PACK_ROOT) -> list[dict[str, Any]]:
    valid_cats = {c["id"] for c in json.loads((root / "collections/taxonomy.json").read_text(encoding="utf-8"))["categories"]}; res = []
    res_p = lambda s: Path(s) if Path(s).is_absolute() else (base_dir / s).resolve()
    chk_cat = lambda c: c if c in valid_cats else (_ for _ in ()).throw(ValueError(f"Unknown category {c!r}"))
    for it in spec.get("assets", [spec]):
        mode = it.get("mode", "atomic_cutout")
        if mode in ("atomic_cutout", "modular_part"):
            im = _norm_canvas(extract_foreground_rgba(Image.open(res_p(it["source"])), clear_interior_chroma=bool(it.get("clear_interior_chroma", True)), trim_px=int(it.get("trim_px", 1))), canvas_size=int(it.get("canvas_size", 794)), pad=int(it.get("pad", 26)))
            res.append(_store_asset(root, im, it["asset_id"], chk_cat(it["category"]), mode, "modular_kit_part" if mode == "modular_part" else "universal_atomic", it, it.get("registration") or {"pivot": {"x": 0.5, "y": 0.5}}))
        elif mode == "morph_pair":
            pid, fc, tc, csz = it["pair_id"], it["from"], it["to"], int(it.get("canvas_size", 794))
            ia, ib = extract_foreground_rgba(Image.open(res_p(fc["source"])), trim_px=int(it.get("trim_px", 1))), extract_foreground_rgba(Image.open(res_p(tc["source"])), trim_px=int(it.get("trim_px", 1)))
            jbox = None
            if ia.size == ib.size:
                ya, xa = np.where(np.array(ia)[..., 3] >= 25); yb, xb = np.where(np.array(ib)[..., 3] >= 25)
                jbox = (min(int(xa.min()), int(xb.min())), min(int(ya.min()), int(yb.min())), max(int(xa.max()), int(xb.max())) + 1, max(int(ya.max()), int(yb.max())) + 1)
            na, nb = _crop_to_canvas(ia, jbox, csz), _crop_to_canvas(ib, jbox, csz); ma, mb = np.array(na)[..., 3] >= 25, np.array(nb)[..., 3] >= 25
            pe = {"pair_id": pid, "from_asset_id": fc["asset_id"], "to_asset_id": tc["asset_id"], "silhouette_alpha_iou": round(int((ma & mb).sum()) / max(1, int((ma | mb).sum())), 4), "narrative_transition": it.get("narrative_transition", "")}
            for sc, nim, att in ((fc, na, None), (tc, nb, pe)): res.append(_store_asset(root, nim, sc["asset_id"], chk_cat(sc.get("category", it["category"])), "morph_pair_member", "paired_morph", {**sc, "tags": sc.get("tags", it.get("tags", [])), "license": it.get("license", "Apache-2.0")}, {"pivot": {"x": 0.5, "y": 0.5}, "pair_id": pid}, pair_entry=att))
        elif mode == "articulated_rig":
            aid, cat, p_ims, p_piv = it["asset_id"], chk_cat(it["category"]), {}, {}
            for pn, pc in it["parts"].items():
                pim = extract_foreground_rgba(Image.open(res_p(pc["source"])), trim_px=int(pc.get("trim_px", 1))); ys, xs = np.where(np.array(pim)[..., 3] >= 25)
                if not len(xs): raise ValueError(f"Empty alpha on rig part {pn}")
                cp = pim.crop((max(0, int(xs.min()) - 4), max(0, int(ys.min()) - 4), min(pim.width, int(xs.max()) + 5), min(pim.height, int(ys.max()) + 5))); ms = int(pc.get("max_span", 480))
                if max(cp.size) > ms: cp = cp.resize((max(1, int(round(cp.width * ms / max(cp.size)))), max(1, int(round(cp.height * ms / max(cp.size))))), Image.Resampling.LANCZOS)
                ca = np.array(cp); ca[ca[..., 3] <= 10] = 0; p_ims[pn] = Image.fromarray(ca, "RGBA"); pv = pc.get("pivot", [0.5, 0.5]); p_piv[pn] = (float(pv[0]), float(pv[1]), float(pc.get("baseRot", 0.0)))
            atlas, pls = pack_sprite_atlas(p_ims); pspec = {pn: {"x": px, "y": py, "w": pw, "h": ph, "pivotX": p_piv[pn][0], "pivotY": p_piv[pn][1], **({"baseRot": p_piv[pn][2]} if abs(p_piv[pn][2]) > 1e-6 else {})} for pn, (px, py, pw, ph) in pls.items()}
            rdoc = {"schema": "opl.autocast_assets.articulated_rig.v1", "rig_id": it.get("rig_id", aid), "rig_family": it.get("rig_family", "mechanism_rig"), "atlas_asset_id": aid, "logical_width": it.get("logical_width", 640), "logical_height": it.get("logical_height", 640), "origin": it.get("origin", [320, 320]), "parts": pspec, "nodes": it["nodes"]}
            prel = f"qa/rigs/{aid}_poses.jpg"; render_articulated_rig_pose_sheet(atlas, rdoc, root / prel)
            res.append(_store_asset(root, atlas, aid, cat, "articulated_rig", "composable_rig", it, {"pivot": {"x": 0.5, "y": 0.5}, "pose_board_path": prel, "anchors": {"ground": {"x": 0.5, "y": 0.94}}}, rig_doc=rdoc))
        else: raise ValueError(f"Unsupported pack mode: {mode}")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--spec", type=Path, required=True); ap.add_argument("--root", type=Path, default=PACK_ROOT); a = ap.parse_args()
    packed = pack_from_spec(json.loads(a.spec.read_text(encoding="utf-8")), a.spec.resolve().parent, root=a.root.resolve())
    print(json.dumps({"ok": True, "packed_count": len(packed), "asset_ids": [r["asset_id"] for r in packed]}, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
