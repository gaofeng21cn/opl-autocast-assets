---
name: opl-autocast-assets
description: Discover, verify, and stage content-addressed 2.5D papercut-theatre cutouts, 1:1 silhouette-locked reveal pairs, and lyric-free stage music from opl-autocast-assets into OPL AutoCast animation projects.
---

# OPL AutoCast Assets Skill

Use `tools/query_assets.py` to search, verify, and stage lossless RGBA 2.5D papercut cutouts and stage BGM by exact SHA-256 revision:

```bash
# Search by keyword, category, or tag
python3 tools/query_assets.py --query pithos
python3 tools/query_assets.py --category mythology_antiquity

# Verify all SHA-256 payloads
python3 tools/query_assets.py --verify

# Stage selected cutouts directly into an OPL AutoCast episode project
python3 tools/query_assets.py --stage-to-project /path/to/episode --asset-id pandora_pithos_closed --asset-id pandora_pithos_hope
```

Private author-specific character rigs remain outside this public library and can be mounted locally via `OPL_AUTOCAST_PERSONA_ASSETS_DIR` or `--persona-overlay-dir`.
