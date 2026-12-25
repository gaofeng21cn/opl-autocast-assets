#!/usr/bin/env python3
"""Pack, defringe, QA-render, losslessly encode, and atomically register 2.5D papercut assets.

Uses mature lightweight libraries (`scipy.ndimage` for connected-component labeling & morphology,
`rectpack` MaxRects for sprite-atlas bin packing, and `Pillow` built-in exact lossless WebP)
with clean pure-NumPy/Pillow fallbacks when optional build-host packages are absent.

All shared JSON writes obey `SM-R2` (sibling temp file + flush + fsync + atomic `os.replace`).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import tempfile
import uuid
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    from scipy import ndimage as _ndi  # type: ignore[import-untyped]
except ImportError:
    _ndi = None

try:
    import rectpack as _rectpack  # type: ignore[import-untyped]
except ImportError:
    _rectpack = None

PACK_ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_ID_PREFIXES = ("host_persona_", "private_author_", "papercut_fullbody")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write_text(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = content.encode("utf-8")
    tmp = target.with_name(f".{target.name}.tmp.{os.getpid()}.{uuid.uuid4().hex[:8]}")
    try:
        with tmp.open("wb") as fh:
            fh.write(raw)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def atomic_write_json(target: Path, payload: Any) -> None:
    atomic_write_text(target, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ):
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def detect_background_mode(arr: np.ndarray) -> str:
    corners = [arr[0, 0], arr[0, -1], arr[-1, 0], arr[-1, -1]]
    if all(int(c[3]) <= 12 for c in corners) and float((arr[..., 3] <= 12).mean()) > 0.12:
        return "rgba"
    rgb_corners = np.array([c[:3] for c in corners], dtype=np.float32)
    r_c, g_c, b_c = rgb_corners[:, 0], rgb_corners[:, 1], rgb_corners[:, 2]
    mag_c = np.maximum(0.0, np.minimum(r_c, b_c) - g_c) / 255.0
    if float(mag_c.mean()) > 0.22:
        return "magenta"
    if float(rgb_corners.min()) >= 236.0 and float(np.std(rgb_corners)) < 10.0:
        return "white"
    if float(rgb_corners[:, 1].mean() - np.maximum(r_c, b_c).mean()) > 55.0:
        return "green"
    return "magenta"


def _border_seed_propagation(seed: np.ndarray, mask: np.ndarray) -> np.ndarray:
    if _ndi is not None:
        return _ndi.binary_propagation(seed, mask=mask)
    cur = seed & mask
    while True:
        nxt = cur.copy()
        nxt[1:, :] |= cur[:-1, :]
        nxt[:-1, :] |= cur[1:, :]
        nxt[:, 1:] |= cur[:, :-1]
        nxt[:, :-1] |= cur[:, 1:]
        nxt &= mask
        if np.array_equal(nxt, cur):
            return cur
        cur = nxt


def _manhattan_distance_capped(bg: np.ndarray, max_dist: int = 4) -> np.ndarray:
    if _ndi is not None:
        dt = _ndi.distance_transform_cdt(~bg, metric="taxicab")
        return np.clip(dt, 0, max_dist).astype(np.int16)
    dist = np.where(bg, 0, max_dist).astype(np.int16)
    for d in range(1, max_dist):
        prev = dist == (d - 1)
        nbr = np.zeros_like(prev)
        nbr[1:, :] |= prev[:-1, :]
        nbr[:-1, :] |= prev[1:, :]
        nbr[:, 1:] |= prev[:, :-1]
        nbr[:, :-1] |= prev[:, 1:]
        dist[(dist > d) & nbr] = d
    return dist


def extract_foreground_rgba(
    src_im: Image.Image,
    *,
    clear_interior_chroma: bool = True,
    trim_px: int = 1,
) -> Image.Image:
    """Extract clean zero-fringe RGBA from native transparent PNG, #FF00FF magenta, #00FF00 green, or pure white."""
    arr = np.array(src_im.convert("RGBA"))
    mode = detect_background_mode(arr)

    if mode == "rgba":
        out = arr.copy()
        out[..., 3] = np.where(out[..., 3] <= 10, 0, out[..., 3])
        out[out[..., 3] == 0, :3] = 0
        return defringe_cutout_edge(Image.fromarray(out, "RGBA"), trim_px=max(0, trim_px - 1))

    rgb = arr[..., :3].astype(np.float32) / 255.0
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    if mode == "magenta":
        chroma = np.maximum(0.0, np.minimum(r, b) - g)
        start_th, step_th = 0.24, 0.18
    elif mode == "green":
        chroma = np.maximum(0.0, g - np.maximum(r, b))
        start_th, step_th = 0.24, 0.18
    else:
        max_ch = np.maximum(np.maximum(r, g), b)
        min_ch = np.minimum(np.minimum(r, g), b)
        chroma = np.where((min_ch > 0.91) & ((max_ch - min_ch) < 0.065), min_ch, 0.0)
        start_th, step_th = 0.92, 0.90

    border = np.zeros_like(chroma, dtype=bool)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    bg = _border_seed_propagation(border & (chroma > start_th), chroma > step_th)

    if clear_interior_chroma and mode == "magenta":
        bg = bg | ((~bg) & (r > 0.72) & (b > 0.72) & (g < 0.28) & (np.abs(r - b) < 0.22))
    elif clear_interior_chroma and mode == "green":
        bg = bg | ((~bg) & (g > 0.72) & (r < 0.28) & (b < 0.28))

    dist = _manhattan_distance_capped(bg, max_dist=4)
    alpha = np.where(bg, 0.0, 1.0)
    if mode in ("magenta", "green"):
        for d_val, scale_f in ((1, 0.85), (2, 0.96)):
            m_e = dist == d_val
            t = np.clip((chroma[m_e] - 0.05) / 0.22, 0.0, 1.0)
            alpha[m_e] = (1.0 - t * t * (3.0 - 2.0 * t)) * scale_f

        bd = (dist >= 1) & (dist <= 3)
        a_safe = np.maximum(alpha[bd], 0.25)
        bg_w = 1.0 - alpha[bd]
        rgb_out = rgb.copy()
        if mode == "magenta":
            rr = np.clip((r[bd] - bg_w * 0.94) / a_safe, 0.0, 1.0)
            bb = np.clip((b[bd] - bg_w * 0.94) / a_safe, 0.0, 1.0)
            spill = np.maximum(0.0, np.minimum(rr, bb) - g[bd])
            rgb_out[bd, 0] = np.maximum(0.0, rr - spill * 1.12)
            rgb_out[bd, 1] = g[bd]
            rgb_out[bd, 2] = np.maximum(0.0, bb - spill * 1.12)
        else:
            gg = np.clip((g[bd] - bg_w * 0.94) / a_safe, 0.0, 1.0)
            spill = np.maximum(0.0, gg - np.maximum(r[bd], b[bd]))
            rgb_out[bd, 0] = r[bd]
            rgb_out[bd, 1] = np.maximum(0.0, gg - spill * 1.12)
            rgb_out[bd, 2] = b[bd]
    else:
        rgb_out = rgb.copy()
        alpha[dist == 1] = 0.78

    rgb_out[bg] = 0.0
    out = np.zeros((*bg.shape, 4), dtype=np.uint8)
    out[..., :3] = np.clip(rgb_out * 255.0, 0, 255).astype(np.uint8)
    a_u8 = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    a_u8[a_u8 <= 10] = 0
    out[a_u8 == 0, :3] = 0
    out[..., 3] = a_u8
    return defringe_cutout_edge(Image.fromarray(out, "RGBA"), trim_px=trim_px)


def defringe_cutout_edge(im: Image.Image, trim_px: int = 1) -> Image.Image:
    arr = np.array(im.convert("RGBA")).astype(np.float32)
    a = arr[..., 3]
    h, w = a.shape
    opaque = a >= 220
    rgb = arr[..., :3].copy()
    cur_valid = opaque.copy()
    for _ in range(3):
        next_valid = cur_valid.copy()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sy0, sy1 = max(0, -dy), min(h, h - dy)
            sx0, sx1 = max(0, -dx), min(w, w - dx)
            dy0, dx0 = max(0, dy), max(0, dx)
            upd = cur_valid[sy0:sy1, sx0:sx1] & ~next_valid[dy0 : dy0 + (sy1 - sy0), dx0 : dx0 + (sx1 - sx0)]
            if np.any(upd):
                rgb[dy0 : dy0 + (sy1 - sy0), dx0 : dx0 + (sx1 - sx0)][upd] = rgb[sy0:sy1, sx0:sx1][upd]
                next_valid[dy0 : dy0 + (sy1 - sy0), dx0 : dx0 + (sx1 - sx0)] |= upd
        cur_valid = next_valid

    if trim_px > 0:
        inner = a >= 80
        for _ in range(trim_px):
            if _ndi is not None:
                eroded = _ndi.binary_erosion(inner, border_value=0)
            else:
                eroded = inner.copy()
                eroded[1:, :] &= inner[:-1, :]
                eroded[:-1, :] &= inner[1:, :]
                eroded[:, 1:] &= inner[:, :-1]
                eroded[:, :-1] &= inner[:, 1:]
            a = np.where(~eroded, a * 0.25, a)
            a = np.where(a < 28, 0.0, a)
            inner = eroded

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mag = np.maximum(0.0, np.minimum(r, b) - g)
    spill = (a > 0) & (~opaque) & (mag > 10.0)
    rgb[spill, 0] = np.clip(rgb[spill, 0] - mag[spill] * 1.15, 0, 255)
    rgb[spill, 2] = np.clip(rgb[spill, 2] - mag[spill] * 1.15, 0, 255)

    a_u8 = np.clip(a, 0, 255).astype(np.uint8)
    a_u8[a_u8 <= 10] = 0
    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    out[a_u8 == 0, :3] = 0
    out[..., 3] = a_u8
    return Image.fromarray(out, "RGBA")


def find_alpha_components(im: Image.Image, min_area: int = 900) -> list[dict[str, Any]]:
    """Label 4-connected foreground components via `scipy.ndimage.label` (with numpy fallback)."""
    fg = np.array(im.convert("RGBA"))[..., 3] >= 25
    comps: list[dict[str, Any]] = []
    if _ndi is not None:
        labels, num = _ndi.label(fg)
        if num == 0:
            return []
        slices = _ndi.find_objects(labels)
        for idx, slc in enumerate(slices, start=1):
            if slc is None:
                continue
            ys_sl, xs_sl = slc
            sub = labels[ys_sl, xs_sl] == idx
            area = int(sub.sum())
            if area < min_area:
                continue
            ly, lx = np.nonzero(sub)
            y0, y1 = int(ys_sl.start), int(ys_sl.stop)
            x0, x1 = int(xs_sl.start), int(xs_sl.stop)
            comps.append({
                "area": area,
                "bbox": (x0, y0, x1, y1),
                "cx": float(lx.mean() + x0),
                "cy": float(ly.mean() + y0),
                "mask": sub,
            })
    else:
        from collections import deque
        h, w = fg.shape
        visited = np.zeros_like(fg, dtype=bool)
        for y in range(h):
            for x in range(w):
                if fg[y, x] and not visited[y, x]:
                    q = deque([(x, y)])
                    visited[y, x] = True
                    pts_x: list[int] = []
                    pts_y: list[int] = []
                    while q:
                        cx, cy = q.popleft()
                        pts_x.append(cx)
                        pts_y.append(cy)
                        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < w and 0 <= ny < h and fg[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q.append((nx, ny))
                    if len(pts_x) >= min_area:
                        x0, x1 = min(pts_x), max(pts_x) + 1
                        y0, y1 = min(pts_y), max(pts_y) + 1
                        local_mask = np.zeros((y1 - y0, x1 - x0), dtype=bool)
                        local_mask[np.array(pts_y) - y0, np.array(pts_x) - x0] = True
                        comps.append({
                            "area": len(pts_x),
                            "bbox": (x0, y0, x1, y1),
                            "cx": float(np.mean(pts_x)),
                            "cy": float(np.mean(pts_y)),
                            "mask": local_mask,
                        })
    comps.sort(key=lambda c: c["area"], reverse=True)
    return comps


def normalize_cutout_canvas(
    rgba: Image.Image,
    *,
    canvas_size: int = 794,
    pad: int = 26,
    keep_secondary_ratio: float = 0.06,
    reject_multi_platter: bool = True,
    fixed_crop_box: tuple[int, int, int, int] | None = None,
) -> tuple[Image.Image, list[int]]:
    """Crop foreground cleanly, optionally reject multi-object platters, and center on square RGBA canvas."""
    comps = find_alpha_components(rgba, min_area=700)
    if not comps:
        raise ValueError("No visible foreground cutout detected after extraction")

    main_area = comps[0]["area"]
    large_islands = [c for c in comps if c["area"] >= main_area * 0.18]
    if reject_multi_platter and len(large_islands) >= 3:
        raise ValueError(
            f"Detected {len(large_islands)} separated major objects in one image; "
            "atomic_cutout requires a single coherent subject (or split into articulated_rig / modular_part)."
        )

    kept = [c for c in comps if c["area"] >= main_area * keep_secondary_ratio]
    arr = np.array(rgba.convert("RGBA"))
    keep_mask = np.zeros(arr.shape[:2], dtype=bool)
    for c in kept:
        x0, y0, x1, y1 = c["bbox"]
        keep_mask[y0:y1, x0:x1] |= c["mask"]

    if _ndi is not None:
        dil = _ndi.binary_dilation(keep_mask, structure=np.ones((5, 5), dtype=bool))
    else:
        dil = keep_mask.copy()
        h_g, w_g = dil.shape
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                sy0, sy1 = max(0, -dy), min(h_g, h_g - dy)
                sx0, sx1 = max(0, -dx), min(w_g, w_g - dx)
                dy0, dx0 = max(0, dy), max(0, dx)
                dil[dy0 : dy0 + (sy1 - sy0), dx0 : dx0 + (sx1 - sx0)] |= keep_mask[sy0:sy1, sx0:sx1]
    arr[~dil] = 0
    cleaned = Image.fromarray(arr, "RGBA")

    if fixed_crop_box is not None:
        crop_box = fixed_crop_box
    else:
        ys, xs = np.where(arr[..., 3] >= 25)
        crop_box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)

    cropped = cleaned.crop(crop_box)
    target_span = canvas_size - pad * 2
    scale = min(target_span / max(1, cropped.width), target_span / max(1, cropped.height))
    nw = max(1, int(round(cropped.width * scale)))
    nh = max(1, int(round(cropped.height * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    canvas.paste(resized, ((canvas_size - nw) // 2, (canvas_size - nh) // 2))
    c_arr = np.array(canvas)
    c_arr[c_arr[..., 3] <= 10] = 0
    ys2, xs2 = np.where(c_arr[..., 3] >= 25)
    bounds = [int(xs2.min()), int(ys2.min()), int(xs2.max()) + 1, int(ys2.max()) + 1]
    return Image.fromarray(c_arr, "RGBA"), bounds


def encode_lossless_webp(im: Image.Image, out_webp: Path) -> str:
    """Encode RGBA image via Pillow built-in exact lossless WebP (`exact=True`) + bit-identical readback."""
    out_webp.parent.mkdir(parents=True, exist_ok=True)
    tmp_webp = out_webp.with_name(f".{out_webp.name}.tmp.{os.getpid()}.{uuid.uuid4().hex[:8]}")
    rgba = im.convert("RGBA")
    try:
        rgba.save(tmp_webp, format="WEBP", lossless=True, exact=True, quality=100, method=4)
        with Image.open(tmp_webp) as verify_im:
            if verify_im.convert("RGBA").tobytes() != rgba.tobytes():
                raise RuntimeError("Lossless WebP RGBA byte readback mismatch")
        with tmp_webp.open("rb") as fh:
            os.fsync(fh.fileno())
        os.replace(tmp_webp, out_webp)
    finally:
        tmp_webp.unlink(missing_ok=True)
    return sha256_file(out_webp)


def render_tri_background_qa_board(asset_id: str, im: Image.Image, digest: str, out_jpg: Path) -> None:
    """Render standardized 3-background (#F6EFE0 ivory, #193732 deep pine, #362B31 dark walnut) QA board."""
    bgs = [(246, 239, 224), (25, 55, 50), (54, 43, 49)]
    tile_w, tile_h, footer_h = 330, 270, 34
    board = Image.new("RGB", (tile_w * 3, tile_h + footer_h), (255, 255, 255))
    rgba = im.convert("RGBA")
    arr = np.array(rgba)
    ys, xs = np.where(arr[..., 3] >= 20)
    if len(xs):
        rgba = rgba.crop((max(0, int(xs.min()) - 8), max(0, int(ys.min()) - 8), min(rgba.width, int(xs.max()) + 9), min(rgba.height, int(ys.max()) + 9)))
    sc = min((tile_w - 44) / max(1, rgba.width), (tile_h - 44) / max(1, rgba.height))
    tw, th = max(1, int(round(rgba.width * sc))), max(1, int(round(rgba.height * sc)))
    thumb = rgba.resize((tw, th), Image.Resampling.LANCZOS)

    for idx, bg_rgb in enumerate(bgs):
        panel = Image.new("RGBA", (tile_w, tile_h), (*bg_rgb, 255))
        panel.alpha_composite(thumb, ((tile_w - tw) // 2, (tile_h - th) // 2))
        board.paste(panel.convert("RGB"), (idx * tile_w, 0))

    draw = ImageDraw.Draw(board)
    w0, h0 = im.size
    draw.text((14, tile_h + 9), f"{asset_id} ({w0}x{h0}, lossless WebP, sha={digest[:12]})", fill=(35, 35, 35), font=load_font(13))
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    board.save(buf, format="JPEG", quality=86, optimize=True)
    out_jpg.write_bytes(buf.getvalue())


def pack_sprite_atlas(parts: dict[str, Image.Image], max_width: int = 1480, padding: int = 16) -> tuple[Image.Image, dict[str, tuple[int, int, int, int]]]:
    """Pack RGBA sprite parts into a compact non-overlapping atlas using `rectpack` MaxRects (with shelf fallback)."""
    placements: dict[str, tuple[int, int, int, int]] = {}
    if _rectpack is not None and parts:
        packer = _rectpack.newPacker(rotation=False)
        for name, im in sorted(parts.items()):
            packer.add_rect(im.width + padding, im.height + padding, rid=name)
        max_h = sum(im.height + padding * 2 for im in parts.values()) + padding * 2
        bin_w = max(max_width, max(im.width + padding * 2 for im in parts.values()))
        packer.add_bin(bin_w - padding, max_h)
        packer.pack()
        rects = packer.rect_list()
        if len(rects) == len(parts):
            used_w, used_h = 0, 0
            for _, rx, ry, rw, rh, rid in rects:
                pw, ph = rw - padding, rh - padding
                px, py = rx + padding, ry + padding
                placements[str(rid)] = (px, py, pw, ph)
                used_w = max(used_w, px + pw + padding)
                used_h = max(used_h, py + ph + padding)
            atlas = Image.new("RGBA", (max(512, used_w), max(64, used_h)), (0, 0, 0, 0))
            for name, (px, py, _, _) in placements.items():
                atlas.paste(parts[name], (px, py))
            return atlas, placements

    ordered = sorted(parts.items(), key=lambda kv: (-kv[1].height, kv[0]))
    x, y, row_h, used_w = padding, padding, 0, 0
    for name, im in ordered:
        if x + im.width + padding > max_width and x > padding:
            x = padding
            y += row_h + padding
            row_h = 0
        placements[name] = (x, y, im.width, im.height)
        x += im.width + padding
        row_h = max(row_h, im.height)
        used_w = max(used_w, x)
    atlas = Image.new("RGBA", (min(max_width, max(512, used_w)), y + row_h + padding), (0, 0, 0, 0))
    for name, (px, py, _, _) in placements.items():
        atlas.paste(parts[name], (px, py))
    return atlas, placements


def evaluate_rig_pose(rig_doc: dict[str, Any], t_sec: float) -> dict[str, tuple[float, float, float, float]]:
    """Compute world `(x, y, rot, scale)` for each node in `rig_doc` at `t_sec`."""
    nodes = rig_doc["nodes"]
    solved: dict[str, tuple[float, float, float, float]] = {}
    by_id = {n["id"]: n for n in nodes}

    def solve_node(nid: str) -> tuple[float, float, float, float]:
        if nid in solved:
            return solved[nid]
        node = by_id[nid]
        m = node.get("motion") or {"kind": "static"}
        kind = m.get("kind", "static")
        spd = float(m.get("speed", 1.0))
        amp = float(m.get("amplitude", 0.18))
        ph = float(m.get("phase", 0.0))
        d_rot, dx, dy = 0.0, 0.0, 0.0
        if kind == "rotate_continuous":
            d_rot = t_sec * spd + ph
        elif kind in ("oscillate", "wave_tentacle", "flap_wing"):
            d_rot = math.sin(t_sec * spd * 2.0 * math.pi + ph) * amp
        elif kind == "pendulum_damped":
            d_rot = math.exp(-0.35 * t_sec) * math.cos(t_sec * spd * 2.0 * math.pi + ph) * amp
        elif kind == "hinge_open":
            t0 = float(m.get("startAt", 0.2))
            dur = max(0.1, float(m.get("duration", 1.0)))
            u = max(0.0, min(1.0, (t_sec - t0) / dur))
            d_rot = (0.5 - 0.5 * math.cos(u * math.pi)) * amp
        elif kind == "slide":
            u = 0.5 - 0.5 * math.cos(min(1.0, max(0.0, t_sec * spd)) * math.pi)
            dx, dy = float(m.get("dx", 0.0)) * u, float(m.get("dy", 0.0)) * u

        local_x, local_y = float(node["x"]) + dx, float(node["y"]) + dy
        local_rot = float(node.get("restRot", 0.0)) + d_rot
        local_sc = float(node.get("scale", 1.0))

        pid = node.get("parentId")
        if pid and pid in by_id:
            px, py, prot, psc = solve_node(pid)
            p_node = by_id[pid]
            rel_x = (local_x - float(p_node["x"])) * psc
            rel_y = (local_y - float(p_node["y"])) * psc
            cr, sr = math.cos(prot), math.sin(prot)
            res = (px + rel_x * cr - rel_y * sr, py + rel_x * sr + rel_y * cr, prot + local_rot, psc * local_sc)
        else:
            res = (local_x, local_y, local_rot, local_sc)
        solved[nid] = res
        return res

    for n in nodes:
        solve_node(n["id"])
    return solved


def render_articulated_rig_pose_sheet(atlas: Image.Image, rig_doc: dict[str, Any], out_jpg: Path) -> None:
    """Render 4 time-sampled kinematic poses across light/dark stage mats to verify joint pivots & zero seam gaps."""
    samples = [
        (0.0, "t = 0.0s (Initial Rest / Ivory Mat)", (246, 239, 224), (24, 52, 46), False),
        (0.75, "t = 0.75s (Mid-Motion / Deep Pine)", (25, 55, 50), (244, 236, 218), False),
        (1.45, "t = 1.45s (Peak Articulation + Joint Pivots)", (239, 230, 210), (24, 52, 46), True),
        (2.20, "t = 2.20s (Counter-Phase / Dark Walnut)", (54, 43, 49), (244, 236, 218), False),
    ]
    tw, th = 420, 340
    sheet = Image.new("RGB", (tw * 2, th * 2), (245, 239, 226))
    lw, lh = max(1.0, float(rig_doc["logical_width"])), max(1.0, float(rig_doc["logical_height"]))
    ox, oy = float(rig_doc["origin"][0]), float(rig_doc["origin"][1])
    font = load_font(14)

    for idx, (t_sec, label, bg_rgb, txt_rgb, show_pivots) in enumerate(samples):
        tile = Image.new("RGBA", (tw, th), (*bg_rgb, 255))
        layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        scale = min((tw * 0.76) / lw, (th * 0.76) / lh)
        cx, cy = tw * 0.5, th * 0.54 + (oy - lh * 0.5) * scale
        poses = evaluate_rig_pose(rig_doc, t_sec)
        pivot_pts: list[tuple[float, float]] = []

        for node in sorted(rig_doc["nodes"], key=lambda n: int(n.get("zIndex", 0))):
            p_meta = rig_doc["parts"][node["part"]]
            wx_l, wy_l, w_rot, w_sc = poses[node["id"]]
            sx, sy = cx + (wx_l - ox) * scale, cy + (wy_l - oy) * scale
            pivot_pts.append((sx, sy))

            part_im = atlas.crop((int(p_meta["x"]), int(p_meta["y"]), int(p_meta["x"] + p_meta["w"]), int(p_meta["y"] + p_meta["h"])))
            s_eff = scale * w_sc
            sw, sh = max(1, int(round(part_im.width * s_eff))), max(1, int(round(part_im.height * s_eff)))
            scaled = part_im.resize((sw, sh), Image.Resampling.LANCZOS)
            pad_r = int(math.ceil(math.hypot(sw, sh))) + 4
            canv = Image.new("RGBA", (pad_r * 2, pad_r * 2), (0, 0, 0, 0))
            canv.paste(scaled, (int(round(pad_r - float(p_meta["pivotX"]) * sw)), int(round(pad_r - float(p_meta["pivotY"]) * sh))))
            rot_im = canv.rotate(-math.degrees(w_rot + float(p_meta.get("baseRot", 0.0))), resample=Image.Resampling.BICUBIC)
            layer.alpha_composite(rot_im, (int(round(sx - pad_r)), int(round(sy - pad_r))))

        tile.alpha_composite(layer, (0, 0))
        draw = ImageDraw.Draw(tile)
        if show_pivots:
            for px, py in pivot_pts:
                draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(218, 56, 42, 235), outline=(255, 255, 255, 240))
        draw.text((12, 10), label, fill=(*txt_rgb, 255), font=font)
        sheet.paste(tile.convert("RGB"), ((idx % 2) * tw, (idx // 2) * th))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    sheet.save(buf, format="JPEG", quality=85, optimize=True)
    out_jpg.write_bytes(buf.getvalue())


def _validate_public_safety(asset_id: str, meta_blob: str) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", asset_id):
        raise ValueError(f"Invalid asset_id: {asset_id}")
    low = (asset_id + " " + meta_blob).lower()
    for tok in FORBIDDEN_ID_PREFIXES:
        if tok in low:
            raise ValueError(f"Public library privacy boundary: private persona token {tok!r} forbidden in opl-autocast-assets")


def upsert_catalog_record(
    root: Path,
    record: dict[str, Any],
    *,
    rig_doc: dict[str, Any] | None = None,
    morph_pair_entry: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Atomically write `entries/<id>/<rev>/record.json`, update `catalog.json` and `collections/*.json`."""
    aid, rev = record["asset_id"], record["revision"]
    entry_dir = root / "entries" / aid / rev
    entry_dir.mkdir(parents=True, exist_ok=True)
    if rig_doc is not None:
        rig_rel = f"entries/{aid}/{rev}/rig.json"
        atomic_write_json(root / rig_rel, rig_doc)
        record.setdefault("registration", {})["rig_path"] = rig_rel
    atomic_write_json(entry_dir / "record.json", record)

    cat_p = root / "catalog.json"
    cat_doc = json.loads(cat_p.read_text(encoding="utf-8"))
    cat_doc["assets"] = [a for a in (cat_doc.get("assets") or []) if a.get("asset_id") != aid] + [record]

    if morph_pair_entry is not None:
        cat_doc["paired_reveal_sets"] = [
            p for p in (cat_doc.get("paired_reveal_sets") or []) if p.get("pair_id") != morph_pair_entry["pair_id"]
        ] + [morph_pair_entry]
        mp_p = root / "collections/morph-pairs.json"
        mp_doc = json.loads(mp_p.read_text(encoding="utf-8")) if mp_p.is_file() else {"schema": "opl.autocast_assets.morph_pairs.v1", "pairs": []}
        mp_doc["pairs"] = [p for p in mp_doc.get("pairs", []) if p.get("pair_id") != morph_pair_entry["pair_id"]] + [morph_pair_entry]
        atomic_write_json(mp_p, mp_doc)

    if rig_doc is not None:
        rigs_p = root / "collections/rigs.json"
        rigs_doc = json.loads(rigs_p.read_text(encoding="utf-8")) if rigs_p.is_file() else {"schema": "opl.autocast_assets.rigs_index.v1", "rigs": []}
        rig_summary = {
            "rig_id": rig_doc["rig_id"],
            "rig_family": rig_doc["rig_family"],
            "atlas_asset_id": aid,
            "revision": rev,
            "rig_path": f"entries/{aid}/{rev}/rig.json",
            "pose_board_path": record.get("registration", {}).get("pose_board_path"),
            "part_count": len(rig_doc["parts"]),
            "node_count": len(rig_doc["nodes"]),
            "title": record["title"],
            "category": record["category"],
            "tags": record["tags"],
        }
        rigs_doc["rigs"] = [r for r in rigs_doc.get("rigs", []) if r.get("rig_id") != rig_doc["rig_id"]] + [rig_summary]
        atomic_write_json(rigs_p, rigs_doc)

    cur_p = root / "collections/curation.json"
    if cur_p.is_file():
        cur_doc = json.loads(cur_p.read_text(encoding="utf-8"))
        cur_doc.setdefault("assets", {})[aid] = {
            "asset_kind": record["asset_kind"],
            "reuse_policy": record["reuse_policy"],
            "status": record["status"],
            "revision": rev,
        }
        if "summary" in cur_doc:
            by_k: dict[str, int] = {}
            for meta in cur_doc["assets"].values():
                k = meta.get("asset_kind", "atomic_cutout")
                by_k[k] = by_k.get(k, 0) + 1
            cur_doc["summary"] = {"total_assets": len(cur_doc["assets"]), "by_asset_kind": by_k}
        atomic_write_json(cur_p, cur_doc)

    atomic_write_json(cat_p, cat_doc)
    return record


def pack_from_spec(spec: dict[str, Any], base_dir: Path, root: Path = PACK_ROOT) -> list[dict[str, Any]]:
    taxonomy = json.loads((root / "collections/taxonomy.json").read_text(encoding="utf-8"))
    valid_cats = {c["id"] for c in taxonomy["categories"]}
    results: list[dict[str, Any]] = []

    for item in spec.get("assets", [spec]):
        mode = item.get("mode", "atomic_cutout")
        if mode in ("atomic_cutout", "modular_part"):
            aid, cat = item["asset_id"], item["category"]
            if cat not in valid_cats:
                raise ValueError(f"Unknown category {cat!r} for {aid}")
            _validate_public_safety(aid, json.dumps(item, ensure_ascii=False))
            src_p = Path(item["source"])
            if not src_p.is_absolute():
                src_p = (base_dir / src_p).resolve()
            extracted = extract_foreground_rgba(
                Image.open(src_p),
                clear_interior_chroma=bool(item.get("clear_interior_chroma", True)),
                trim_px=int(item.get("trim_px", 1)),
            )
            norm_im, bounds = normalize_cutout_canvas(
                extracted,
                canvas_size=int(item.get("canvas_size", 794)),
                pad=int(item.get("pad", 26)),
                keep_secondary_ratio=float(item.get("keep_secondary_ratio", 0.06)),
                reject_multi_platter=bool(item.get("reject_multi_platter", True)),
            )
            with tempfile.NamedTemporaryFile(suffix=".webp", delete=False) as tf:
                tmp_webp = Path(tf.name)
            digest = encode_lossless_webp(norm_im, tmp_webp)
            dst_webp = root / "payloads" / f"{digest}.webp"
            dst_webp.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(tmp_webp), str(dst_webp))
            qa_rel = f"qa/boards/{aid}_qa.jpg"
            render_tri_background_qa_board(aid, norm_im, digest, root / qa_rel)

            rev = digest[:20]
            rec = {
                "asset_id": aid,
                "revision": rev,
                "sha256": digest,
                "size_bytes": dst_webp.stat().st_size,
                "width": norm_im.width,
                "height": norm_im.height,
                "alpha_bounds": bounds,
                "format": "image/webp",
                "lossless": True,
                "style_id": "papercut_theatre",
                "category": cat,
                "asset_kind": mode,
                "reuse_policy": "modular_kit_part" if mode == "modular_part" else "universal_atomic",
                "title": item["title"],
                "visual_meaning": item["visual_meaning"],
                "must_not_imply": item["must_not_imply"],
                "tags": item["tags"],
                "registration": item.get("registration") or {
                    "pivot": {"x": 0.5, "y": 0.5},
                    "anchors": {"ground": {"x": 0.5, "y": round(bounds[3] / norm_im.height, 3)}, "top": {"x": 0.5, "y": round(bounds[1] / norm_im.height, 3)}},
                },
                "payload_path": f"payloads/{digest}.webp",
                "qa_board_path": qa_rel,
                "status": "approved_direct_use",
                "license": item.get("license", "Apache-2.0"),
            }
            upsert_catalog_record(root, rec)
            results.append(rec)

        elif mode == "morph_pair":
            pair_id, from_cfg, to_cfg = item["pair_id"], item["from"], item["to"]
            p_from = Path(from_cfg["source"]) if Path(from_cfg["source"]).is_absolute() else (base_dir / from_cfg["source"]).resolve()
            p_to = Path(to_cfg["source"]) if Path(to_cfg["source"]).is_absolute() else (base_dir / to_cfg["source"]).resolve()

            im_a = extract_foreground_rgba(Image.open(p_from), trim_px=int(item.get("trim_px", 1)))
            im_b = extract_foreground_rgba(Image.open(p_to), trim_px=int(item.get("trim_px", 1)))
            if im_a.size == im_b.size:
                ya, xa = np.where(np.array(im_a)[..., 3] >= 25)
                yb, xb = np.where(np.array(im_b)[..., 3] >= 25)
                joint_crop: tuple[int, int, int, int] | None = (
                    min(int(xa.min()), int(xb.min())),
                    min(int(ya.min()), int(yb.min())),
                    max(int(xa.max()), int(xb.max())) + 1,
                    max(int(ya.max()), int(yb.max())) + 1,
                )
            else:
                joint_crop = None

            csz = int(item.get("canvas_size", 794))
            norm_a, bounds_a = normalize_cutout_canvas(im_a, canvas_size=csz, reject_multi_platter=False, fixed_crop_box=joint_crop)
            norm_b, bounds_b = normalize_cutout_canvas(im_b, canvas_size=csz, reject_multi_platter=False, fixed_crop_box=joint_crop)
            mask_a, mask_b = np.array(norm_a)[..., 3] >= 25, np.array(norm_b)[..., 3] >= 25
            iou = round(int((mask_a & mask_b).sum()) / max(1, int((mask_a | mask_b).sum())), 4)

            pair_entry = {
                "pair_id": pair_id,
                "from_asset_id": from_cfg["asset_id"],
                "to_asset_id": to_cfg["asset_id"],
                "silhouette_alpha_iou": iou,
                "narrative_transition": item.get("narrative_transition", ""),
            }
            for sub_cfg, norm_im, bounds, attach_pair in ((from_cfg, norm_a, bounds_a, None), (to_cfg, norm_b, bounds_b, pair_entry)):
                aid = sub_cfg["asset_id"]
                cat = sub_cfg.get("category", item["category"])
                if cat not in valid_cats:
                    raise ValueError(f"Unknown category {cat!r} for {aid}")
                _validate_public_safety(aid, json.dumps(sub_cfg, ensure_ascii=False))
                with tempfile.NamedTemporaryFile(suffix=".webp", delete=False) as tf:
                    tmp_webp = Path(tf.name)
                digest = encode_lossless_webp(norm_im, tmp_webp)
                dst_webp = root / "payloads" / f"{digest}.webp"
                dst_webp.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(tmp_webp), str(dst_webp))
                qa_rel = f"qa/boards/{aid}_qa.jpg"
                render_tri_background_qa_board(aid, norm_im, digest, root / qa_rel)
                rev = digest[:20]
                rec = {
                    "asset_id": aid,
                    "revision": rev,
                    "sha256": digest,
                    "size_bytes": dst_webp.stat().st_size,
                    "width": norm_im.width,
                    "height": norm_im.height,
                    "alpha_bounds": bounds,
                    "format": "image/webp",
                    "lossless": True,
                    "style_id": "papercut_theatre",
                    "category": cat,
                    "asset_kind": "morph_pair_member",
                    "reuse_policy": "paired_morph",
                    "title": sub_cfg["title"],
                    "visual_meaning": sub_cfg["visual_meaning"],
                    "must_not_imply": sub_cfg["must_not_imply"],
                    "tags": sub_cfg.get("tags", item.get("tags", [])),
                    "registration": {
                        "pivot": {"x": 0.5, "y": 0.5},
                        "pair_id": pair_id,
                        "anchors": {"ground": {"x": 0.5, "y": round(bounds[3] / norm_im.height, 3)}},
                    },
                    "payload_path": f"payloads/{digest}.webp",
                    "qa_board_path": qa_rel,
                    "status": "approved_direct_use",
                    "license": item.get("license", "Apache-2.0"),
                }
                upsert_catalog_record(root, rec, morph_pair_entry=attach_pair)
                results.append(rec)

        elif mode == "articulated_rig":
            aid, cat = item["asset_id"], item["category"]
            if cat not in valid_cats:
                raise ValueError(f"Unknown category {cat!r} for {aid}")
            _validate_public_safety(aid, json.dumps(item, ensure_ascii=False))

            part_images: dict[str, Image.Image] = {}
            part_pivots: dict[str, tuple[float, float, float]] = {}
            for p_name, p_cfg in item["parts"].items():
                p_src = Path(p_cfg["source"]) if Path(p_cfg["source"]).is_absolute() else (base_dir / p_cfg["source"]).resolve()
                p_im = extract_foreground_rgba(Image.open(p_src), trim_px=int(p_cfg.get("trim_px", 1)))
                ys, xs = np.where(np.array(p_im)[..., 3] >= 25)
                if not len(xs):
                    raise ValueError(f"Empty alpha on rig part {p_name}")
                crop_p = p_im.crop((max(0, int(xs.min()) - 4), max(0, int(ys.min()) - 4), min(p_im.width, int(xs.max()) + 5), min(p_im.height, int(ys.max()) + 5)))
                max_span = int(p_cfg.get("max_span", 480))
                if max(crop_p.size) > max_span:
                    sc = max_span / max(crop_p.size)
                    crop_p = crop_p.resize((max(1, int(round(crop_p.width * sc))), max(1, int(round(crop_p.height * sc)))), Image.Resampling.LANCZOS)
                c_arr = np.array(crop_p)
                c_arr[c_arr[..., 3] <= 10] = 0
                part_images[p_name] = Image.fromarray(c_arr, "RGBA")
                piv = p_cfg.get("pivot", [0.5, 0.5])
                part_pivots[p_name] = (float(piv[0]), float(piv[1]), float(p_cfg.get("baseRot", 0.0)))

            atlas_im, placements = pack_sprite_atlas(part_images)
            with tempfile.NamedTemporaryFile(suffix=".webp", delete=False) as tf:
                tmp_webp = Path(tf.name)
            digest = encode_lossless_webp(atlas_im, tmp_webp)
            dst_webp = root / "payloads" / f"{digest}.webp"
            dst_webp.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(tmp_webp), str(dst_webp))

            qa_rel = f"qa/boards/{aid}_qa.jpg"
            render_tri_background_qa_board(aid, atlas_im, digest, root / qa_rel)

            parts_spec = {}
            for p_name, (px, py, pw, ph) in placements.items():
                pvx, pvy, brot = part_pivots[p_name]
                entry_p: dict[str, Any] = {"x": px, "y": py, "w": pw, "h": ph, "pivotX": pvx, "pivotY": pvy}
                if abs(brot) > 1e-6:
                    entry_p["baseRot"] = brot
                parts_spec[p_name] = entry_p

            rig_doc = {
                "schema": "opl.autocast_assets.articulated_rig.v1",
                "rig_id": item.get("rig_id", aid),
                "rig_family": item.get("rig_family", "mechanism_rig"),
                "atlas_asset_id": aid,
                "logical_width": item.get("logical_width", 640),
                "logical_height": item.get("logical_height", 640),
                "origin": item.get("origin", [320, 320]),
                "parts": parts_spec,
                "nodes": item["nodes"],
            }
            pose_rel = f"qa/rigs/{aid}_poses.jpg"
            render_articulated_rig_pose_sheet(atlas_im, rig_doc, root / pose_rel)

            ys_a, xs_a = np.where(np.array(atlas_im)[..., 3] >= 25)
            bounds = [int(xs_a.min()), int(ys_a.min()), int(xs_a.max()) + 1, int(ys_a.max()) + 1]
            rev = digest[:20]
            rec = {
                "asset_id": aid,
                "revision": rev,
                "sha256": digest,
                "size_bytes": dst_webp.stat().st_size,
                "width": atlas_im.width,
                "height": atlas_im.height,
                "alpha_bounds": bounds,
                "format": "image/webp",
                "lossless": True,
                "style_id": "papercut_theatre",
                "category": cat,
                "asset_kind": "articulated_rig",
                "reuse_policy": "composable_rig",
                "title": item["title"],
                "visual_meaning": item["visual_meaning"],
                "must_not_imply": item["must_not_imply"],
                "tags": item["tags"],
                "registration": {
                    "pivot": {"x": 0.5, "y": 0.5},
                    "rig_path": f"entries/{aid}/{rev}/rig.json",
                    "pose_board_path": pose_rel,
                    "anchors": {"ground": {"x": 0.5, "y": 0.94}},
                },
                "payload_path": f"payloads/{digest}.webp",
                "qa_board_path": qa_rel,
                "status": "approved_direct_use",
                "license": item.get("license", "Apache-2.0"),
            }
            upsert_catalog_record(root, rec, rig_doc=rig_doc)
            results.append(rec)
        else:
            raise ValueError(f"Unsupported pack mode: {mode}")

    return results


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spec", type=Path, required=True, help="JSON pack specification path")
    ap.add_argument("--root", type=Path, default=PACK_ROOT)
    args = ap.parse_args()
    spec_doc = json.loads(args.spec.read_text(encoding="utf-8"))
    packed = pack_from_spec(spec_doc, args.spec.resolve().parent, root=args.root.resolve())
    print(json.dumps({"ok": True, "packed_count": len(packed), "asset_ids": [r["asset_id"] for r in packed]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
