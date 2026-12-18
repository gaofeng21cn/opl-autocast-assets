#!/usr/bin/env python3
"""Materialize staged papercut cutouts & classical acoustic BGM into opl-autocast-assets catalog."""
from __future__ import annotations

import array
import hashlib
import json
import math
import shutil
import tarfile
import wave
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]
STAGING_TAR = PACK_ROOT / ".staging/opl_autocast_myth_assets.tar.gz"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def synthesize_classical_lyre_bgm(out_wav: Path, duration_sec: float = 48.0, rate: int = 48000) -> dict:
    """Synthesize a warm, gentle, loop-friendly Mediterranean lyre / plucked acoustic harp BGM (48kHz stereo)."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_frames = int(duration_sec * rate)
    left = [0.0] * n_frames
    right = [0.0] * n_frames

    # Gentle Aegean Dorian / Aeolian arpeggio progression (A minor -> F major7 -> G6 -> E7sus4/Am9), 48s seamless cycle
    chords = [
        # (start_beat, freqs_hz)
        (0, [220.00, 261.63, 329.63, 392.00, 440.00]),   # Am7
        (8, [174.61, 220.00, 261.63, 329.63, 440.00]),   # Fmaj7
        (16, [196.00, 246.94, 293.66, 392.00, 493.88]),  # G6
        (24, [164.81, 220.00, 293.66, 329.63, 392.00]),  # Em7/A
        (32, [146.83, 220.00, 261.63, 349.23, 440.00]),  # Dm7
        (40, [220.00, 261.63, 329.63, 440.00, 523.25]),  # Am(add9)
        (48, [174.61, 220.00, 261.63, 329.63, 392.00]),  # Fmaj9
        (56, [196.00, 246.94, 293.66, 329.63, 440.00]),  # G6/9 -> resolves smoothly back to Am7
    ]
    sec_per_beat = duration_sec / 64.0  # 80 BPM gentle narrative pulse

    # Warm soft modal pad underneath
    for c_start, freqs in chords:
        t0 = c_start * sec_per_beat
        span = 8.0 * sec_per_beat
        i0 = int(t0 * rate)
        i1 = min(n_frames, int((t0 + span + 0.8) * rate))
        root_f, fifth_f = freqs[0] * 0.5, freqs[2] * 0.5
        for idx in range(i0, i1):
            dt = (idx - i0) / rate
            env = math.sin(math.pi * min(1.0, dt / (span + 0.8))) ** 1.4
            pad = 0.038 * env * (
                math.sin(2.0 * math.pi * root_f * dt)
                + 0.55 * math.sin(2.0 * math.pi * fifth_f * dt + 0.4)
            )
            left[idx] += pad * 0.96
            right[idx] += pad * 1.04

    # Plucked acoustic lyre / harp arpeggio notes
    pattern = [0, 2, 1, 3, 4, 3, 2, 1]
    for c_start, freqs in chords:
        for step in range(16):
            note_idx = pattern[step % len(pattern)]
            freq = freqs[note_idx] * (2.0 if step in (4, 12) else 1.0)
            note_t0 = (c_start + step * 0.5) * sec_per_beat
            note_dur = 2.1
            i0 = int(note_t0 * rate)
            i1 = min(n_frames, i0 + int(note_dur * rate))
            pan = 0.35 + 0.30 * ((step % 5) / 4.0)
            vel = 0.115 if (step % 4 == 0) else 0.078
            for idx in range(i0, i1):
                dt = (idx - i0) / rate
                attack = min(1.0, dt / 0.012)
                decay = math.exp(-dt * 2.45)
                overtone_decay = math.exp(-dt * 5.8)
                sig = vel * attack * (
                    decay * math.sin(2.0 * math.pi * freq * dt)
                    + 0.28 * overtone_decay * math.sin(2.0 * math.pi * freq * 2.0 * dt)
                    + 0.09 * overtone_decay * math.sin(2.0 * math.pi * freq * 3.0 * dt)
                )
                left[idx] += sig * (1.0 - pan * 0.45)
                right[idx] += sig * (0.55 + pan * 0.45)

    pcm = array.array("h")
    for l_v, r_v in zip(left, right):
        pcm.append(int(max(-0.92, min(0.92, l_v)) * 32767))
        pcm.append(int(max(-0.92, min(0.92, r_v)) * 32767))

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm.tobytes())

    digest = sha256_file(out_wav)
    return {
        "audio_id": "classical_myth_papercut_v1",
        "category": "stage_props_audio",
        "kind": "bgm_loop",
        "title": {"zh-CN": "古典竖琴与里拉琴纸剧场无词配乐", "en-US": "Classical Lyre & Harp Paper-Theatre Loop"},
        "sample_rate_hz": rate,
        "channels": 2,
        "duration_seconds": duration_sec,
        "lyric_free": True,
        "loopable": True,
        "payload_path": "assets/audio/bgm/classical_myth_papercut_v1.wav",
        "sha256": digest,
        "size_bytes": out_wav.stat().st_size,
    }


def main() -> int:
    if not STAGING_TAR.is_file():
        raise FileNotFoundError(f"Missing staged asset archive: {STAGING_TAR}")

    unpack_dir = PACK_ROOT / ".staging/unpacked"
    if unpack_dir.exists():
        shutil.rmtree(unpack_dir)
    unpack_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(STAGING_TAR, "r:gz") as tf:
        tf.extractall(unpack_dir)

    records_doc = json.loads((unpack_dir / "records.json").read_text(encoding="utf-8"))
    catalog_assets = []

    (PACK_ROOT / "payloads").mkdir(parents=True, exist_ok=True)
    (PACK_ROOT / "qa/boards").mkdir(parents=True, exist_ok=True)
    shutil.copy2(unpack_dir / "greek_mythology_assets_qa_contact.jpg", PACK_ROOT / "qa/greek_mythology_assets_qa_contact.jpg")

    for rec in records_doc["assets"]:
        aid = rec["asset_id"]
        rev = rec["revision"]
        digest = rec["sha256"]
        src_webp = unpack_dir / "payloads" / f"{aid}.webp"
        dst_webp = PACK_ROOT / "payloads" / f"{digest}.webp"
        shutil.copy2(src_webp, dst_webp)
        if sha256_file(dst_webp) != digest:
            raise RuntimeError(f"Digest mismatch unpacking {aid}")

        src_qa = unpack_dir / "qa_boards" / f"{aid}_qa.jpg"
        dst_qa = PACK_ROOT / "qa/boards" / f"{aid}_qa.jpg"
        shutil.copy2(src_qa, dst_qa)

        entry_dir = PACK_ROOT / "entries" / aid / rev
        entry_dir.mkdir(parents=True, exist_ok=True)
        full_rec = {
            **rec,
            "payload_path": f"payloads/{digest}.webp",
            "qa_board_path": f"qa/boards/{aid}_qa.jpg",
            "status": "approved_direct_use",
            "license": "Apache-2.0",
        }
        (entry_dir / "record.json").write_text(json.dumps(full_rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        catalog_assets.append(full_rec)

    bgm_rec = synthesize_classical_lyre_bgm(PACK_ROOT / "assets/audio/bgm/classical_myth_papercut_v1.wav")

    catalog_doc = {
        "schema": "opl.autocast_assets.catalog.v1",
        "package_id": "opl-autocast-assets",
        "version": "0.1.0",
        "default_style_id": "papercut_theatre",
        "paired_reveal_sets": [
            {
                "pair_id": "pandora_pithos_closed_to_hope",
                "from_asset_id": "pandora_pithos_closed",
                "to_asset_id": "pandora_pithos_hope",
                "jar_body_alpha_iou": records_doc.get("jar_body_iou"),
            }
        ],
        "assets": catalog_assets,
        "audio": [bgm_rec],
    }
    (PACK_ROOT / "catalog.json").write_text(json.dumps(catalog_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.rmtree(PACK_ROOT / ".staging", ignore_errors=True)
    print(json.dumps({"ok": True, "assets": len(catalog_assets), "audio": 1, "jar_body_iou": records_doc.get("jar_body_iou")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
