# 内容寻址存储与项目导入

## 目录构成（`v2` 标准结构）

```text
opl-autocast-assets/
├── catalog.json                  # 顶层自描述总目（opl.autocast_assets.catalog.v2）
├── schemas/                      # 资产记录、多部件可动骨架与槽位拼装 JSON Schema
│   ├── asset-record.schema.json
│   ├── articulated-rig.schema.json
│   └── assembly.schema.json
├── collections/                  # 结构化语义索引（零重复二进制）
│   ├── taxonomy.json             # 12 大跨学科分类与原子化/可拼接设计准则
│   ├── curation.json             # 全部资产的 asset_kind 与 reuse_policy 策展分层表
│   ├── rigs.json                 # 多部件可动骨架与机械机关组件索引
│   ├── morph-pairs.json          # 实测 Alpha IoU 的 1:1 锁轮廓状态叠化对索引
│   ├── assemblies.json           # 多资产槽位动态拼装组合索引
│   └── audio.json                # 无词无缝循环剧场配乐与纸张拟音索引
├── entries/<asset_id>/<rev>/     # 版本化元数据记录（record.json + 可选 rig.json）
├── payloads/<sha256>.webp        # 32-bit 无损 RGBA WebP 内容寻址存储池
├── qa/
│   ├── boards/<asset_id>_qa.jpg  # 象牙白 / 深松石绿 / 暗胡桃木三底色零溢色质检板
│   └── rigs/<rig_id>_poses.jpg   # 可动骨架 4 时间采样姿态与关节枢轴接缝质检板
└── tools/                        # 检索暂存、打包消溢色、拼盘拆解、单集契合度审计与全量校验
```

## 一键导入单集工程（自动携带 `rig.json`）

在 `OPL AutoCast` 单集工程中使用 `tools/query_assets.py --stage-to-project` 可校验 SHA-256 并自动写入 `asset_manifest.json`、`assets/imported/<asset_id>.webp` 与 `qa/asset_reviews/`；当导入资产为 `articulated_rig` 时，工具会同步将对应的 `<asset_id>.rig.json` 暂存至 `assets/imported/` 并在 `registration.rig_spec_path` 中绑定：

```bash
python3 tools/query_assets.py \
  --stage-to-project /path/to/episode_project \
  --asset-id zhang_heng_seismoscope_pendulum_rig_v1 \
  --asset-id lycurgus_dichroic_cup_emerald_front \
  --asset-id lycurgus_dichroic_cup_ruby_backlit
```

## 本地私有角色叠加层（Persona Overlay）

公开库不包含任何特定账号的专属主讲人纸偶或克隆声线。创作者在本地工作台中可将私有角色原件（`<persona_id>.webp`、`<persona_id>.record.json`、`<persona_id>.rig.json`）存放在独立私有目录，并通过环境变量 `OPL_AUTOCAST_PERSONA_ASSETS_DIR` 或 `--persona-overlay-dir` 在本地无损叠加检索与暂存，无需改动公开库目录。
