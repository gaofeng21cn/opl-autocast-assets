#!/usr/bin/env python3
"""Full catalog, Draft 2020-12 JSON Schema, SHA-256 payload, articulated rig, QA-board, link, and privacy audit."""
from __future__ import annotations

import hashlib
import json
import os
import re
import wave
from pathlib import Path

try:
    from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
except ImportError:
    Draft202012Validator = None

ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_PUBLIC_PATTERNS = [
    re.compile(r"192\.168\.\d+\.\d+"),
    re.compile(r"100\.\d+\.\d+\.\d+"),
    re.compile(r"/Users/[A-Za-z0-9_-]+"),
    re.compile(r"/Volumes/[A-Za-z0-9_-]+"),
    re.compile(r"traveling[_-]anthropologist", re.IGNORECASE),
    re.compile(r"旅行中的人类学家"),
    re.compile(r"Dr\.咩"),
]

VALID_ASSET_KINDS = {
    "atomic_cutout",
    "articulated_rig",
    "morph_pair_member",
    "modular_part",
    "composite_platter",
}
VALID_REUSE_POLICIES = {
    "universal_atomic",
    "composable_rig",
    "paired_morph",
    "modular_kit_part",
    "exact_source_episode_only",
}
IGNORED_SCAN_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".venv",
    ".ruff_cache",
    ".staging",
    ".staging_raw",
}
IGNORED_SCAN_NAMES = {".DS_Store"}
IGNORED_SCAN_SUFFIXES = {".webp", ".png", ".jpg", ".wav", ".pyc"}


def _iter_public_text_files(root: Path) -> list[Path]:
    """Return non-ignored text files under root while pruning local env and cache dirs."""
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_SCAN_DIRS)
        base = Path(dirpath)
        for name in sorted(filenames):
            if name in IGNORED_SCAN_NAMES:
                continue
            p = base / name
            if p.suffix.lower() in IGNORED_SCAN_SUFFIXES:
                continue
            files.append(p)
    return files


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_confined(root: Path, rel_path: str, label: str) -> Path:
    assert isinstance(rel_path, str) and rel_path.strip(), f"Empty {label} path"
    raw = rel_path.strip()
    assert not raw.startswith(("/", "\\", "~")), f"Absolute {label} path forbidden: {raw!r}"
    assert ".." not in Path(raw).parts, f"Traversal {label} path forbidden: {raw!r}"
    canon_root = root.resolve()
    resolved = (canon_root / raw).resolve()
    assert resolved.is_relative_to(canon_root), f"Path escapes repo root ({label}): {raw!r}"
    return resolved


def _load_schema_validator(schema_path: Path):
    assert schema_path.is_file(), f"Missing schema file {schema_path.relative_to(ROOT)}"
    if Draft202012Validator is None:
        raise RuntimeError(
            "jsonschema is required for catalog verification (install with `pip install jsonschema>=4.20,<5`)"
        )
    schema_doc = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema_doc)
    return Draft202012Validator(schema_doc)


def verify_all() -> dict:
    pkg = json.loads((ROOT / "opl-package.json").read_text(encoding="utf-8"))
    assert pkg["schema_version"] == "opl.package.v2"
    assert pkg["identity"]["id"] == "opl-autocast-assets"

    asset_validator = _load_schema_validator(ROOT / "schemas/asset-record.schema.json")
    rig_validator = _load_schema_validator(ROOT / "schemas/articulated-rig.schema.json")
    asm_validator = _load_schema_validator(ROOT / "schemas/assembly.schema.json")

    taxonomy = json.loads((ROOT / "collections/taxonomy.json").read_text(encoding="utf-8"))
    valid_cats = {c["id"] for c in taxonomy["categories"]}
    assert len(valid_cats) >= 12, f"Expected >= 12 fine-grained categories, got {len(valid_cats)}"

    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    assets = catalog.get("assets") or []
    assert len(assets) >= 102, f"Expected >= 102 public cutouts/rigs, got {len(assets)}"

    seen_ids: set[str] = set()
    by_kind: dict[str, int] = {}
    verified_rigs = 0

    for item in assets:
        aid = item["asset_id"]
        if asset_validator is not None:
            asset_validator.validate(item)
        assert aid not in seen_ids, f"Duplicate asset_id: {aid}"
        seen_ids.add(aid)
        assert item["category"] in valid_cats, f"Unknown category {item['category']} for {aid}"
        ak = item.get("asset_kind")
        rp = item.get("reuse_policy")
        assert ak in VALID_ASSET_KINDS, f"Invalid asset_kind {ak!r} on {aid}"
        assert rp in VALID_REUSE_POLICIES, f"Invalid reuse_policy {rp!r} on {aid}"
        by_kind[ak] = by_kind.get(ak, 0) + 1

        payload = _resolve_confined(ROOT, item["payload_path"], f"payload:{aid}")
        assert payload.is_file(), f"Missing payload for {aid}: {payload}"
        assert sha256_file(payload) == item["sha256"], f"SHA-256 mismatch for {aid}"
        raw = payload.read_bytes()
        assert raw[:4] == b"RIFF" and raw[8:12] == b"WEBP", f"Invalid WebP header for {aid}"
        if item.get("qa_board_path"):
            qa_p = _resolve_confined(ROOT, item["qa_board_path"], f"qa_board:{aid}")
            assert qa_p.is_file(), f"Missing QA board for {aid}"
        entry_dir = _resolve_confined(ROOT, f"entries/{aid}/{item['revision']}", f"entry:{aid}")
        assert (entry_dir / "record.json").is_file(), f"Missing canonical record.json for {aid}"

        if ak == "articulated_rig":
            reg = item.get("registration") or {}
            rig_rel = reg.get("rig_path")
            assert rig_rel, f"Missing rig.json for articulated_rig {aid}"
            rig_path = _resolve_confined(ROOT, rig_rel, f"rig:{aid}")
            assert rig_path.is_file(), f"Missing rig.json for articulated_rig {aid}"
            rig_doc = json.loads(rig_path.read_text(encoding="utf-8"))
            rig_validator.validate(rig_doc)
            assert rig_doc.get("schema") == "opl.autocast_assets.articulated_rig.v1"
            parts = rig_doc.get("parts") or {}
            nodes = rig_doc.get("nodes") or []
            assert len(parts) >= 2 and len(nodes) >= 2, f"Articulated rig {aid} requires >= 2 parts & nodes"
            node_ids = {n["id"] for n in nodes}
            for n in nodes:
                assert n["part"] in parts, f"Rig {aid} node {n['id']} references unknown part {n['part']}"
                if n.get("parentId"):
                    assert n["parentId"] in node_ids, f"Rig {aid} node {n['id']} references unknown parent {n['parentId']}"
            pose_rel = reg.get("pose_board_path")
            if pose_rel:
                pose_p = _resolve_confined(ROOT, pose_rel, f"pose_board:{aid}")
                assert pose_p.is_file(), f"Missing pose QA sheet for {aid}: {pose_rel}"
            verified_rigs += 1

    for col_name in ("curation.json", "rigs.json", "assemblies.json", "morph-pairs.json", "audio.json"):
        assert (ROOT / "collections" / col_name).is_file(), f"Missing collections/{col_name}"

    mp_doc = json.loads((ROOT / "collections/morph-pairs.json").read_text(encoding="utf-8"))
    for pair in mp_doc.get("pairs") or []:
        assert pair["from_asset_id"] in seen_ids, f"Morph pair missing from_asset_id {pair['from_asset_id']}"
        assert pair["to_asset_id"] in seen_ids, f"Morph pair missing to_asset_id {pair['to_asset_id']}"

    asm_doc = json.loads((ROOT / "collections/assemblies.json").read_text(encoding="utf-8"))
    for asm in asm_doc.get("assemblies") or []:
        if asm_validator is not None:
            asm_validator.validate(asm)
        for slot in asm.get("slots") or []:
            if slot.get("asset_id"):
                assert slot["asset_id"] in seen_ids, f"Assembly {asm['assembly_id']} slot references unknown asset {slot['asset_id']}"
        for slot_aid in (asm.get("default_bindings") or {}).values():
            assert slot_aid in seen_ids, f"Assembly {asm['assembly_id']} references unknown asset {slot_aid}"

    audios = catalog.get("audio") or []
    assert len(audios) >= 1, "Expected >= 1 stage BGM loop"
    for aud in audios:
        ap = _resolve_confined(ROOT, aud["payload_path"], f"audio:{aud['audio_id']}")
        assert ap.is_file(), f"Missing audio payload: {ap}"
        assert sha256_file(ap) == aud["sha256"], f"Audio SHA-256 mismatch: {aud['audio_id']}"
        with wave.open(str(ap), "rb") as wf:
            assert wf.getnchannels() == aud["channels"]
            assert wf.getframerate() == aud["sample_rate_hz"]

    for p in _iter_public_text_files(ROOT):
        if p.resolve() == Path(__file__).resolve():
            continue
        text = p.read_text(encoding="utf-8")
        for rx in FORBIDDEN_PUBLIC_PATTERNS:
            m = rx.search(text)
            assert not m, f"Forbidden private/persona pattern {m.group(0)!r} in {p.relative_to(ROOT)}"
        if p.suffix.lower() == ".md":
            for target in re.findall(r"\]\(([^)]+)\)", text):
                if "://" in target or target.startswith("#") or target.startswith("mailto:"):
                    continue
                rel_target = target.split("#", 1)[0].strip()
                if rel_target:
                    assert (p.parent / rel_target).resolve().exists(), f"Broken link {target!r} in {p.relative_to(ROOT)}"

    return {
        "ok": True,
        "version": pkg["identity"]["version"],
        "jsonschema_active": asset_validator is not None,
        "verified_assets": len(assets),
        "verified_rigs": verified_rigs,
        "verified_morph_pairs": len(mp_doc.get("pairs") or []),
        "verified_assemblies": len(asm_doc.get("assemblies") or []),
        "verified_audio": len(audios),
        "by_asset_kind": by_kind,
        "categories_count": len(valid_cats),
    }


if __name__ == "__main__":
    print(json.dumps(verify_all(), ensure_ascii=False, indent=2))
