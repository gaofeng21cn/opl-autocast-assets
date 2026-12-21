#!/usr/bin/env python3
"""Zero-Forced-Reuse Semantic Fitness Auditor & Bespoke Papercut Asset Planner.

Enforces the core asset production rule:
  1. Reuse ONLY when an existing `atomic_cutout`, `articulated_rig`, `modular_part`, or `morph_pair_member`
     genuinely fits the episode's subject, era, and visual mechanism (`fitness_score >= min_atomic_score`).
  2. Block legacy `composite_platter` (`reuse_policy == "exact_source_episode_only"`) from polluting unrelated
     episodes unless the entire platter's topic strongly matches (`fitness_score >= min_platter_score`).
  3. Never pad missing visual slots with random hash-tiebroken unrelated cutouts; instead emit a concrete
     `bespoke_asset_plan` specifying new `atomic_cutout`, `articulated_rig` (skeletal/kinetic), and `morph_pair`
     assets to produce as part of episode creation.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

PACK_ROOT = Path(__file__).resolve().parents[1]

GENERIC_STOP_TOKENS = {
    "papercut", "theatre", "ancient", "history", "myth", "mythology", "civilization",
    "architecture", "mechanisms", "artifacts", "cosmos", "nature", "world", "human",
    "century", "early", "modern", "classic", "classical", "golden", "sacred", "royal",
    "bronze", "metal", "glass", "stone", "wooden", "ocean", "archaeology", "articulated", "rig",
    "人类", "历史", "神话", "古代", "文明", "文化", "世界", "时代", "千年", "百年", "故事",
    "破案", "真相", "秘密", "如何", "为何", "为什么", "背后", "传统", "帝国", "王朝",
    "剪纸", "立体", "示意", "器物", "古典", "传统", "现代", "早期", "发现", "研究",
    "金属", "青铜", "玻璃", "石头", "巨石", "木质", "海洋", "深海", "考古", "实验",
    "可动", "骨架", "组件", "工艺", "技术", "科技", "机关", "工程",
}

RIG_CUE_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("mechanism_rig", ("齿轮", "计算机", "地动仪", "悬垂摆", "天平", "钟", "擒纵", "提花机", "织机", "蒸馏", "发条", "自动机", "星盘", "罗盘", "gear", "antikythera", "seismoscope", "pendulum", "clock", "automata", "loom", "astrolabe")),
    ("vehicle_rig", ("帆船", "沉船", "独木舟", "长船", "战车", "飞艇", "桨帆船", "水密隔舱", "ship", "shipwreck", "canoe", "galleon", "galley", "chariot", "vessel")),
    ("creature_rig", ("海怪", "乌贼", "克拉肯", "鲲鹏", "巨鲸", "信天翁", "雷鸟", "九尾狐", "狮鹫", "原角龙", "神龙", "独眼巨人", "蜘蛛", "大雁", "儒艮", "kraken", "squid", "whale", "albatross", "griffin", "dragon", "fox", "thunderbird", "moai")),
]


def tokenize_semantic(text: str) -> set[str]:
    low = text.lower()
    latin = {w for w in re.findall(r"[a-z]{3,}", low) if w not in GENERIC_STOP_TOKENS}
    cjk_grams: set[str] = set()
    for run in re.findall(r"[\u4e00-\u9fff]{2,}", text):
        for n in (2, 3):
            for i in range(len(run) - n + 1):
                g = run[i : i + n]
                if g not in GENERIC_STOP_TOKENS:
                    cjk_grams.add(g)
    return latin | cjk_grams


def score_catalog_for_episode(
    catalog: dict[str, Any],
    *,
    episode_text: str,
    title_text: str = "",
    min_atomic_score: float = 4.0,
    min_platter_score: float = 11.0,
    max_reused: int = 8,
) -> dict[str, Any]:
    """Score catalog assets with strict anti-platter-bleed and zero-forced-reuse thresholds."""
    ep_tokens = tokenize_semantic(episode_text)
    title_tokens = tokenize_semantic(title_text)

    qualified: list[dict[str, Any]] = []
    rejected_platters: list[dict[str, Any]] = []
    top_raw: list[tuple[float, str, str]] = []

    for row in catalog.get("assets") or []:
        aid = str(row["asset_id"])
        if "papercut_fullbody" in aid:
            continue
        kind = str(row.get("asset_kind") or "atomic_cutout")
        policy = str(row.get("reuse_policy") or "universal_atomic")
        title_obj = row.get("title") or {}
        t_blob = " ".join(str(v) for v in title_obj.values()) if isinstance(title_obj, dict) else str(title_obj)
        id_and_tags = " ".join([aid.replace("_", " "), " ".join(str(t).replace("_", " ") for t in (row.get("tags") or []))])
        meaning_blob = str(row.get("visual_meaning") or "")

        core_toks = tokenize_semantic(f"{id_and_tags} {t_blob}")
        desc_toks = tokenize_semantic(meaning_blob)

        # Weight title/tag exact subject hits 2x higher than incidental prose overlap
        title_hits = len(title_tokens & core_toks)
        body_core_hits = len(ep_tokens & core_toks)
        body_desc_hits = len(ep_tokens & desc_toks)
        score = round(title_hits * 2.2 + body_core_hits * 1.0 + body_desc_hits * 0.35, 2)

        # Composable rigs and atomic cutouts get priority over multi-item platters
        if kind == "articulated_rig":
            score = round(score * 1.25, 2)
        elif kind == "morph_pair_member":
            score = round(score * 1.12, 2)

        top_raw.append((score, aid, kind))

        if policy == "exact_source_episode_only" or kind == "composite_platter":
            # Every sub-clause of a multi-item platter must align, otherwise unrelated side objects leak onto stage!
            zh_title = title_obj.get("zh-CN", "") if isinstance(title_obj, dict) else str(title_obj)
            sub_clauses = [s.strip() for s in re.split(r"[、，]|与|及", zh_title) if len(s.strip()) >= 2]
            matched_sub = sum(1 for sc in sub_clauses if len((ep_tokens | title_tokens) & tokenize_semantic(sc)) >= 1)
            sub_ratio = matched_sub / max(1, len(sub_clauses))
            if score >= min_platter_score and sub_ratio >= 0.66:
                qualified.append({
                    "asset_id": aid,
                    "asset_kind": kind,
                    "reuse_policy": policy,
                    "fitness_score": score,
                    "platter_clause_match_ratio": round(sub_ratio, 2),
                    "title": title_obj,
                })
            elif score >= min_atomic_score:
                rejected_platters.append({
                    "asset_id": aid,
                    "fitness_score": score,
                    "platter_clause_match_ratio": round(sub_ratio, 2),
                    "reason": "composite_platter_contains_unrelated_objects",
                })
        else:
            if score >= min_atomic_score and ((title_hits >= 1 and body_core_hits >= 2) or body_core_hits >= 4):
                qualified.append({
                    "asset_id": aid,
                    "asset_kind": kind,
                    "reuse_policy": policy,
                    "fitness_score": score,
                    "title": title_obj,
                })

    qualified.sort(key=lambda x: x["fitness_score"], reverse=True)
    top_raw.sort(key=lambda x: x[0], reverse=True)
    selected = qualified[:max_reused]

    recommended_rig_family = "mechanism_rig"
    combined_txt = f"{title_text} {episode_text}".lower()
    for fam, kws in RIG_CUE_KEYWORDS:
        if any(k in combined_txt for k in kws):
            recommended_rig_family = fam
            break

    has_rig = any(x["asset_kind"] == "articulated_rig" for x in selected)
    has_morph = any(x["asset_kind"] == "morph_pair_member" for x in selected)
    needs_bespoke = len(selected) < 4 or not has_rig or not has_morph

    return {
        "qualified_reuse_count": len(selected),
        "qualified_assets": selected,
        "blocked_platter_bleed_count": len(rejected_platters),
        "blocked_platters_sample": rejected_platters[:5],
        "has_articulated_rig": has_rig,
        "has_morph_pair": has_morph,
        "needs_bespoke_production": needs_bespoke,
        "recommended_rig_family": recommended_rig_family,
        "top_raw_candidates": [
            {"asset_id": aid, "kind": k, "score": sc} for sc, aid, k in top_raw[:5]
        ],
    }


def plan_episode_bespoke_assets(
    catalog: dict[str, Any],
    nar_doc: dict[str, Any],
    roadmap_ep: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Produce a complete Reuse + Bespoke Asset Creation Plan for one episode."""
    sid = str(nar_doc.get("series_id") or "")
    eid = str(nar_doc.get("episode_id") or "")
    title = str(nar_doc.get("title") or (roadmap_ep or {}).get("title") or eid)
    beats = nar_doc.get("beats") or []
    beat_titles = [str(b.get("title") or "") for b in beats if b.get("title")]
    full_text = " ".join(
        [
            title,
            eid.replace("_", " "),
            *beat_titles,
            *[str(b.get("text") or "") for b in beats],
        ]
    )
    fit = score_catalog_for_episode(catalog, episode_text=full_text, title_text=f"{title} {eid.replace('_', ' ')}")

    bespoke_specs: list[dict[str, Any]] = []
    morph_cfg = (roadmap_ep or {}).get("morph_cutout_pair") or {}
    from_desc = morph_cfg.get("from_artifact") or morph_cfg.get("from_myth")
    to_desc = morph_cfg.get("to_field_scene") or morph_cfg.get("to_history")
    if (from_desc and to_desc) and not fit["has_morph_pair"]:
        stem = re.sub(r"^\d+_|_en$", "", eid)[:36]
        bespoke_specs.append({
            "mode": "morph_pair",
            "pair_id": f"{stem}_climax_morph",
            "from_asset_id": f"{stem}_from_state",
            "from_subject": from_desc,
            "to_asset_id": f"{stem}_to_state",
            "to_subject": to_desc,
            "design_rule": "Lock outer silhouette IoU >= 0.95 on 794x794 RGBA canvas for seamless in-place transformation.",
        })

    if not fit["has_articulated_rig"]:
        stem = re.sub(r"^\d+_|_en$", "", eid)[:34]
        bespoke_specs.append({
            "mode": "articulated_rig",
            "rig_family": fit["recommended_rig_family"],
            "asset_id": f"{stem}_{fit['recommended_rig_family']}_v1",
            "subject_focus": title,
            "design_rule": "Split moving sub-parts (gears/pendulum/limbs/tentacles/hull+sails+oars) onto clean RGBA atlas with calibrated joint pivots in rig.json.",
        })

    needed_atomics = max(0, 4 - fit["qualified_reuse_count"])
    for idx, bt in enumerate(beat_titles[:needed_atomics]):
        stem = re.sub(r"^\d+_|_en$", "", eid)[:30]
        bespoke_specs.append({
            "mode": "atomic_cutout",
            "asset_id": f"{stem}_prop_{idx + 1:02d}",
            "beat_focus": bt,
            "design_rule": "Strictly single coherent artifact/subject per cutout with standardized ground/grip/socket anchors so it snaps cleanly onto theatre apparatuses.",
        })

    return {
        "schema": "opl.autocast.episode_asset_plan.v2",
        "series_id": sid,
        "episode_id": eid,
        "title": title,
        "fitness_audit": fit,
        "bespoke_to_create_count": len(bespoke_specs),
        "bespoke_specs": bespoke_specs,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=PACK_ROOT)
    ap.add_argument("--narration", type=Path, help="Single episode preproduction/narration.json")
    ap.add_argument("--out", type=Path, help="Optional JSON output path")
    args = ap.parse_args()

    cat = json.loads((args.root.resolve() / "catalog.json").read_text(encoding="utf-8"))
    if not args.narration:
        raise SystemExit("--narration is required")
    nar_doc = json.loads(args.narration.read_text(encoding="utf-8"))
    plan = plan_episode_bespoke_assets(cat, nar_doc)
    out_txt = json.dumps(plan, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(out_txt, encoding="utf-8")
    print(out_txt.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
