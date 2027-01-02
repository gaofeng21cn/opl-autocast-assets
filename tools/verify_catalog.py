#!/usr/bin/env python3
"""Thin wrapper over `asset_kit.tooling.verify_catalog_core` plus public-repo privacy, WebP/WAV, and link checks."""
from __future__ import annotations

import json, os, re, sys, wave
from pathlib import Path
try: from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
except ImportError: Draft202012Validator = None

ROOT = Path(__file__).resolve().parents[1]
for _rt in (ROOT / ".ci-deps/opl-autocast/runtime", ROOT.parent / "opl-autocast/runtime"):
    if _rt.is_dir() and str(_rt) not in sys.path: sys.path.insert(0, str(_rt))
from asset_kit.tooling import IGNORED_SCAN_DIRS, IGNORED_SCAN_SUFFIXES, verify_catalog_core  # noqa: E402

FORBIDDEN_PUBLIC_PATTERNS = [re.compile(r"192\.168\.\d+\.\d+"), re.compile(r"100\.\d+\.\d+\.\d+"), re.compile(r"/Users/[A-Za-z0-9_-]+"), re.compile(r"/Volumes/[A-Za-z0-9_-]+"), re.compile(r"traveling[_-]anthropologist", re.IGNORECASE), re.compile(r"旅行中的人类学家"), re.compile(r"Dr\.咩")]


def _iter_public_text_files(root: Path) -> list[Path]:
    return [Path(dp) / n for dp, dns, fns in os.walk(root) if not dns.__setitem__(slice(None), sorted(d for d in dns if d not in (IGNORED_SCAN_DIRS | {".ci-deps"}))) for n in sorted(fns) if n not in {".DS_Store", ".git"} and Path(n).suffix.lower() not in IGNORED_SCAN_SUFFIXES]


def _resolve_confined(root: Path, rel_path: str, label: str) -> Path:
    raw = str(rel_path or "").strip()
    assert raw and not raw.startswith(("/", "\\", "~")) and ".." not in Path(raw).parts, f"Unsafe {label}: {raw!r}"
    canon = root.resolve(); res = (canon / raw).resolve()
    assert res.is_relative_to(canon), f"Path escapes repo root ({label}): {raw!r}"; return res


def _load_schema_validator(schema_path: Path):
    assert schema_path.is_file(), f"Missing schema {schema_path.relative_to(ROOT)}"
    if Draft202012Validator is None: raise RuntimeError("jsonschema is required for catalog verification")
    doc = json.loads(schema_path.read_text(encoding="utf-8")); Draft202012Validator.check_schema(doc); return Draft202012Validator(doc)


def verify_all() -> dict:
    pkg = json.loads((ROOT / "opl-package.json").read_text(encoding="utf-8"))
    assert pkg["schema_version"] == "opl.package.v2" and pkg["identity"]["id"] == "opl-autocast-assets"
    av = _load_schema_validator(ROOT / "schemas/asset-record.schema.json"); rv = _load_schema_validator(ROOT / "schemas/articulated-rig.schema.json"); _load_schema_validator(ROOT / "schemas/assembly.schema.json")
    core = verify_catalog_core(ROOT, forbidden_patterns=None)
    assert core["ok"], f"Catalog verification failed: {core['errors'] + core['drifted_files']}"
    cat = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    for it in cat.get("assets") or []:
        raw = _resolve_confined(ROOT, it["payload_path"], f"payload:{it['asset_id']}").read_bytes()
        assert raw[:4] == b"RIFF" and raw[8:12] == b"WEBP", f"Invalid WebP header for {it['asset_id']}"
        if it.get("asset_kind") == "articulated_rig":
            reg = it.get("registration") or {}; rdoc = json.loads(_resolve_confined(ROOT, reg["rig_path"], f"rig:{it['asset_id']}").read_text(encoding="utf-8"))
            rv.validate(rdoc); parts, nodes = rdoc.get("parts") or {}, rdoc.get("nodes") or []; nids = {n["id"] for n in nodes}
            assert rdoc.get("schema") == "opl.autocast_assets.articulated_rig.v1" and len(parts) >= 2 and len(nodes) >= 2 and all(n["part"] in parts and (not n.get("parentId") or n["parentId"] in nids) for n in nodes)
            if reg.get("pose_board_path"): assert _resolve_confined(ROOT, reg["pose_board_path"], f"pose:{it['asset_id']}").is_file()
    for col in ("curation.json", "rigs.json", "assemblies.json", "morph-pairs.json", "audio.json"): assert (ROOT / "collections" / col).is_file(), f"Missing collections/{col}"
    for aud in cat.get("audio") or []:
        with wave.open(str(_resolve_confined(ROOT, aud["payload_path"], f"audio:{aud['audio_id']}")), "rb") as wf: assert wf.getnchannels() == aud["channels"] and wf.getframerate() == aud["sample_rate_hz"]
    for p in _iter_public_text_files(ROOT):
        if p.resolve() == Path(__file__).resolve(): continue
        txt = p.read_text(encoding="utf-8")
        for rx in FORBIDDEN_PUBLIC_PATTERNS:
            assert not (m := rx.search(txt)), f"Forbidden pattern {m.group(0)!r} in {p.relative_to(ROOT)}"
        if p.suffix.lower() == ".md":
            for tgt in re.findall(r"\]\(([^)]+)\)", txt):
                if (rel := tgt.split("#", 1)[0].strip()) and "://" not in tgt and not tgt.startswith(("#", "mailto:")): assert (p.parent / rel).resolve().exists(), f"Broken link {tgt!r} in {p.relative_to(ROOT)}"
    rj = lambda rel: json.loads((ROOT / rel).read_text(encoding="utf-8"))
    return {"ok": True, "version": pkg["identity"]["version"], "jsonschema_active": av is not None, "accelerator": core.get("accelerator"), "elapsed_ms": core.get("elapsed_ms"), "verified_assets": core["verified_assets"], "verified_rigs": core["verified_rigs"], "verified_morph_pairs": len(rj("collections/morph-pairs.json").get("pairs") or []), "verified_assemblies": len(rj("collections/assemblies.json").get("assemblies") or []), "verified_audio": core["verified_audio"], "by_asset_kind": core["by_asset_kind"], "categories_count": len(rj("collections/taxonomy.json")["categories"])}


if __name__ == "__main__": print(json.dumps(verify_all(), ensure_ascii=False, indent=2))
