#!/usr/bin/env python3
"""Zero-forced-reuse semantic fitness auditor and bespoke papercut asset planner."""
from __future__ import annotations

import argparse, json, re
from pathlib import Path
from typing import Any

PACK_ROOT = Path(__file__).resolve().parents[1]
GENERIC_STOP_TOKENS = {
    "papercut", "theatre", "ancient", "history", "myth", "mythology", "civilization", "architecture", "mechanisms", "artifacts", "cosmos", "nature", "world", "human", "century", "early", "modern", "classic", "classical", "golden", "sacred", "royal", "bronze", "metal", "glass", "stone", "wooden", "ocean", "archaeology", "articulated", "rig",
    "人类", "历史", "神话", "古代", "文明", "文化", "世界", "时代", "千年", "百年", "故事", "破案", "真相", "秘密", "如何", "为何", "为什么", "背后", "传统", "帝国", "王朝", "剪纸", "立体", "示意", "器物", "古典", "现代", "早期", "发现", "研究", "金属", "青铜", "玻璃", "石头", "巨石", "木质", "海洋", "深海", "考古", "实验", "可动", "骨架", "组件", "工艺", "技术", "科技", "机关", "工程",
}
RIG_CUE_KEYWORDS = (
    ("mechanism_rig", ("齿轮", "计算机", "地动仪", "悬垂摆", "天平", "钟", "擒纵", "提花机", "织机", "蒸馏", "发条", "自动机", "星盘", "罗盘", "gear", "antikythera", "seismoscope", "pendulum", "clock", "automata", "loom", "astrolabe")),
    ("vehicle_rig", ("帆船", "沉船", "独木舟", "长船", "战车", "飞艇", "桨帆船", "水密隔舱", "ship", "shipwreck", "canoe", "galleon", "galley", "chariot", "vessel")),
    ("creature_rig", ("海怪", "乌贼", "克拉肯", "鲲鹏", "巨鲸", "信天翁", "雷鸟", "九尾狐", "狮鹫", "原角龙", "神龙", "独眼巨人", "蜘蛛", "大雁", "儒艮", "kraken", "squid", "whale", "albatross", "griffin", "dragon", "fox", "thunderbird", "moai")),
)


def tokenize_semantic(text: str) -> set[str]:
    latin = {w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in GENERIC_STOP_TOKENS}
    cjk = {run[i : i + n] for run in re.findall(r"[\u4e00-\u9fff]{2,}", text) for n in (2, 3) for i in range(len(run) - n + 1) if run[i : i + n] not in GENERIC_STOP_TOKENS}
    return latin | cjk


def score_catalog_for_episode(catalog: dict[str, Any], *, episode_text: str, title_text: str = "", min_atomic_score: float = 4.0, min_platter_score: float = 11.0, max_reused: int = 8) -> dict[str, Any]:
    ep_t, ti_t = tokenize_semantic(episode_text), tokenize_semantic(title_text)
    qual, rej, top = [], [], []
    for row in catalog.get("assets") or []:
        aid = str(row["asset_id"])
        if "papercut_fullbody" in aid: continue
        kind, policy, tobj = str(row.get("asset_kind") or "atomic_cutout"), str(row.get("reuse_policy") or "universal_atomic"), row.get("title") or {}
        tblob = " ".join(str(v) for v in tobj.values()) if isinstance(tobj, dict) else str(tobj)
        core = tokenize_semantic(" ".join([aid.replace("_", " "), " ".join(str(t).replace("_", " ") for t in (row.get("tags") or [])), tblob]))
        desc = tokenize_semantic(str(row.get("visual_meaning") or ""))
        th, bc, bd = len(ti_t & core), len(ep_t & core), len(ep_t & desc)
        sc = round((th * 2.2 + bc + bd * 0.35) * (1.25 if kind == "articulated_rig" else 1.12 if kind == "morph_pair_member" else 1.0), 2)
        top.append((sc, aid, kind))
        if policy == "exact_source_episode_only" or kind == "composite_platter":
            zh = tobj.get("zh-CN", "") if isinstance(tobj, dict) else str(tobj)
            subs = [s.strip() for s in re.split(r"[、，]|与|及", zh) if len(s.strip()) >= 2]
            sr = sum(1 for s in subs if (ep_t | ti_t) & tokenize_semantic(s)) / max(1, len(subs))
            if sc >= min_platter_score and sr >= 0.66: qual.append({"asset_id": aid, "asset_kind": kind, "reuse_policy": policy, "fitness_score": sc, "platter_clause_match_ratio": round(sr, 2), "title": tobj})
            elif sc >= min_atomic_score: rej.append({"asset_id": aid, "fitness_score": sc, "platter_clause_match_ratio": round(sr, 2), "reason": "composite_platter_contains_unrelated_objects"})
        elif sc >= min_atomic_score and ((th >= 1 and bc >= 2) or bc >= 4):
            qual.append({"asset_id": aid, "asset_kind": kind, "reuse_policy": policy, "fitness_score": sc, "title": tobj})
    qual.sort(key=lambda x: -x["fitness_score"]); top.sort(key=lambda x: -x[0]); sel = qual[:max_reused]; comb = f"{title_text} {episode_text}".lower()
    fam = next((f for f, kws in RIG_CUE_KEYWORDS if any(k in comb for k in kws)), "mechanism_rig")
    has_rig, has_morph = any(x["asset_kind"] == "articulated_rig" for x in sel), any(x["asset_kind"] == "morph_pair_member" for x in sel)
    return {"qualified_reuse_count": len(sel), "qualified_assets": sel, "blocked_platter_bleed_count": len(rej), "blocked_platters_sample": rej[:5], "has_articulated_rig": has_rig, "has_morph_pair": has_morph, "needs_bespoke_production": len(sel) < 4 or not has_rig or not has_morph, "recommended_rig_family": fam, "top_raw_candidates": [{"asset_id": a, "kind": k, "score": s} for s, a, k in top[:5]]}


def plan_episode_bespoke_assets(catalog: dict[str, Any], nar_doc: dict[str, Any], roadmap_ep: dict[str, Any] | None = None) -> dict[str, Any]:
    sid, eid = str(nar_doc.get("series_id") or ""), str(nar_doc.get("episode_id") or "")
    title = str(nar_doc.get("title") or (roadmap_ep or {}).get("title") or eid); beats = nar_doc.get("beats") or []; bts = [str(b.get("title") or "") for b in beats if b.get("title")]
    fit = score_catalog_for_episode(catalog, episode_text=" ".join([title, eid.replace("_", " "), *bts, *(str(b.get("text") or "") for b in beats)]), title_text=f"{title} {eid.replace('_', ' ')}")
    specs: list[dict[str, Any]] = []; mc = (roadmap_ep or {}).get("morph_cutout_pair") or {}; fd, td = mc.get("from_artifact") or mc.get("from_myth"), mc.get("to_field_scene") or mc.get("to_history")
    stem = re.sub(r"^\d+_|_en$", "", eid)
    if fd and td and not fit["has_morph_pair"]: specs.append({"mode": "morph_pair", "pair_id": f"{stem[:36]}_climax_morph", "from_asset_id": f"{stem[:36]}_from_state", "from_subject": fd, "to_asset_id": f"{stem[:36]}_to_state", "to_subject": td, "design_rule": "Lock outer silhouette IoU >= 0.95 on 794x794 RGBA canvas."})
    if not fit["has_articulated_rig"]: specs.append({"mode": "articulated_rig", "rig_family": fit["recommended_rig_family"], "asset_id": f"{stem[:34]}_{fit['recommended_rig_family']}_v1", "subject_focus": title, "design_rule": "Split moving sub-parts onto clean RGBA atlas with joint pivots in rig.json."})
    specs.extend({"mode": "atomic_cutout", "asset_id": f"{stem[:30]}_prop_{i + 1:02d}", "beat_focus": bt, "design_rule": "Single coherent subject with standardized anchors."} for i, bt in enumerate(bts[: max(0, 4 - fit["qualified_reuse_count"])]))
    return {"schema": "opl.autocast.episode_asset_plan.v2", "series_id": sid, "episode_id": eid, "title": title, "fitness_audit": fit, "bespoke_to_create_count": len(specs), "bespoke_specs": specs}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--root", type=Path, default=PACK_ROOT); ap.add_argument("--narration", type=Path, required=True); ap.add_argument("--out", type=Path); a = ap.parse_args()
    out = json.dumps(plan_episode_bespoke_assets(json.loads((a.root.resolve() / "catalog.json").read_text(encoding="utf-8")), json.loads(a.narration.read_text(encoding="utf-8"))), ensure_ascii=False, indent=2) + "\n"
    if a.out: a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_text(out, encoding="utf-8")
    print(out.strip()); return 0


if __name__ == "__main__": raise SystemExit(main())
