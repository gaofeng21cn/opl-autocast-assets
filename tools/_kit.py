"""Bootstrap `asset_kit.tooling` with standalone fallback for isolated package installs."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]


def _has_tooling(candidate: Path) -> bool:
    try:
        return (candidate / "asset_kit" / "tooling.py").is_file()
    except OSError:
        return False


def _bootstrap_asset_kit_runtime(root: Path) -> None:
    env_dir = os.environ.get("OPL_AUTOCAST_RUNTIME_DIR", "").strip()
    if env_dir:
        cand = Path(env_dir).expanduser()
        if _has_tooling(cand):
            cand_s = str(cand)
            if cand_s not in sys.path:
                sys.path.insert(0, cand_s)
            return

    try:
        if importlib.util.find_spec("asset_kit.tooling") is not None:
            return
    except (ImportError, ModuleNotFoundError, ValueError):
        pass

    candidates: list[Path] = [
        root / ".ci-deps" / "opl-autocast" / "runtime",
        root.parent / "opl-autocast" / "runtime",
    ]
    packages_root = root.parent.parent
    sibling = packages_root / "opl-autocast"
    try:
        if sibling.is_dir():
            for child in sorted(sibling.iterdir(), reverse=True):
                if child.is_dir():
                    candidates.append(child / "runtime")
            candidates.append(sibling / "runtime")
    except OSError:
        pass
    candidates.append(root / "tools" / "_vendor")

    for cand in candidates:
        if _has_tooling(cand):
            cand_s = str(cand)
            if cand_s not in sys.path:
                sys.path.insert(0, cand_s)
            break


_bootstrap_asset_kit_runtime(PACK_ROOT)

from asset_kit.tooling import (  # noqa: E402,F401
    IGNORED_SCAN_DIRS,
    IGNORED_SCAN_SUFFIXES,
    atomic_write_json,
    encode_lossless_webp,
    extract_foreground_rgba,
    find_alpha_components,
    normalize_cutout_canvas,
    pack_sprite_atlas,
    query_assets_core,
    render_rig_pose_sheet,
    render_tri_background_qa_board,
    sha256_file,
    verify_catalog_core,
)
