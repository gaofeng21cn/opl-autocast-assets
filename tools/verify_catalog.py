#!/usr/bin/env python3
"""Full catalog, SHA-256 payload, QA-board, link, and privacy audit for opl-autocast-assets."""
from __future__ import annotations

import hashlib
import json
import re
import wave
from pathlib import Path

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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_all() -> dict:
    pkg = json.loads((ROOT / "opl-package.json").read_text(encoding="utf-8"))
    assert pkg["schema_version"] == "opl.package.v2"
    assert pkg["identity"]["id"] == "opl-autocast-assets"

    taxonomy = json.loads((ROOT / "collections/taxonomy.json").read_text(encoding="utf-8"))
    valid_cats = {c["id"] for c in taxonomy["categories"]}

    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    assets = catalog.get("assets") or []
    assert len(assets) >= 46, f"Expected >= 46 public cutouts, got {len(assets)}"

    seen_ids: set[str] = set()
    for item in assets:
        aid = item["asset_id"]
        assert aid not in seen_ids, f"Duplicate asset_id: {aid}"
        seen_ids.add(aid)
        assert item["category"] in valid_cats, f"Unknown category {item['category']} for {aid}"
        payload = ROOT / item["payload_path"]
        assert payload.is_file(), f"Missing payload for {aid}: {payload}"
        assert sha256_file(payload) == item["sha256"], f"SHA-256 mismatch for {aid}"
        raw = payload.read_bytes()
        assert raw[:4] == b"RIFF" and raw[8:12] == b"WEBP", f"Invalid WebP header for {aid}"
        if item.get("qa_board_path"):
            assert (ROOT / item["qa_board_path"]).is_file(), f"Missing QA board for {aid}"
        entry_dir = ROOT / "entries" / aid / item["revision"]
        assert (entry_dir / "record.json").is_file() or (entry_dir / "entry.json").is_file(), f"Missing entry record for {aid}"

    audios = catalog.get("audio") or []
    assert len(audios) >= 1, "Expected >= 1 stage BGM loop"
    for aud in audios:
        ap = ROOT / aud["payload_path"]
        assert ap.is_file(), f"Missing audio payload: {ap}"
        assert sha256_file(ap) == aud["sha256"], f"Audio SHA-256 mismatch: {aud['audio_id']}"
        with wave.open(str(ap), "rb") as wf:
            assert wf.getnchannels() == aud["channels"]
            assert wf.getframerate() == aud["sample_rate_hz"]

    # Check Markdown relative links and zero private/persona leaks across tracked text files
    for p in sorted(ROOT.rglob("*")):
        if ".git" in p.parts or "__pycache__" in p.parts or ".pytest_cache" in p.parts or p.is_dir():
            continue
        if p.suffix.lower() in {".webp", ".png", ".jpg", ".wav", ".pyc"}:
            continue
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
        "verified_assets": len(assets),
        "verified_audio": len(audios),
        "categories": sorted(valid_cats),
    }


if __name__ == "__main__":
    print(json.dumps(verify_all(), ensure_ascii=False, indent=2))
