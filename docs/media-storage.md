# 内容寻址存储与项目导入

## 内容寻址布局

每件公开剪纸素材由三部分共同锁定精确版本：

1. **无损透明原件**：`payloads/<sha256>.webp`（32-bit 无损 RGBA WebP，保留卡纸纤维肌理与内闭合镂空透明通道）。
2. **版本元数据**：`entries/<asset_id>/<revision>/record.json`（或 `entry.json`），记录标题、视觉语义（`visual_meaning`）、误用禁区（`must_not_imply`）、锚点枢轴（`registration`）及精确 `sha256`。
3. **多底色质检板**：`qa/boards/<asset_id>_qa.jpg`，在象牙白、深松石绿与暗胡桃木三色底板上验证零品红溢色与边缘干净度。

## 一键导入单集工程

在 `OPL AutoCast` 单集工程中使用 `tools/query_assets.py --stage-to-project` 可校验 SHA-256 并自动写入 `asset_manifest.json`、`assets/imported/<asset_id>.webp` 与 `qa/asset_reviews/`：

```bash
python3 tools/query_assets.py \
  --stage-to-project /path/to/episode_project \
  --asset-id pandora_pithos_closed \
  --asset-id pandora_pithos_hope
```

## 本地私有角色叠加层（Persona Overlay）

公开库不包含任何特定账号的专属主讲人纸偶或克隆声线。创作者在本地工作台中可将私有角色原件（`<persona_id>.webp`、`<persona_id>.record.json`、`<persona_id>.rig.json`）存放在独立私有目录，并通过环境变量 `OPL_AUTOCAST_PERSONA_ASSETS_DIR` 或 `--persona-overlay-dir` 在本地无损叠加检索与暂存，无需改动公开库目录。
