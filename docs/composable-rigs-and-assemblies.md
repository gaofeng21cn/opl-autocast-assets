# 四层可拼接与可动骨架剪纸资产体系

`opl-autocast-assets`（`v2` 架构）遵循**“原子优先、天生可拼可动、契合才复用、缺口即生产”**原则，将公开立体剪纸资产划分为四层标准结构，彻底告别早期多物件粘死拼盘（`composite_platter`）在跨题材复用时出现的异代穿帮问题。

## 四层资产类型（`asset_kind`）与复用策略（`reuse_policy`）

| 层级 | `asset_kind` | `reuse_policy` | 核心形态与舞台动画能力 |
| --- | --- | --- | --- |
| **1. 单主体原子纸件** | `atomic_cutout` / `modular_part` | `universal_atomic` / `modular_kit_part` | 单张无损 RGBA WebP 仅承载单一清晰器物或部件，在 `registration.anchors` 声明 `ground`、`top`、`grip` 或 `socket_*` 锚点，可自由落入天平、古籍、海图、地层剖面或槽位拼装模板。 |
| **2. 1:1 锁轮廓状态叠化对** | `morph_pair_member` | `paired_morph` | 记录于 `collections/morph-pairs.json`，前后两态共享联合裁剪框，实测外轮廓 Alpha `IoU >= 0.90`（如潘多拉陶瓮 `0.9973`、莱库格斯双色玻璃笼杯正光翡翠绿 → 背光宝石红 `1.0000`），支持舞台零抖动原位状态转换。 |
| **3. 多部件可动骨架/机关组件** | `articulated_rig` | `composable_rig` | 记录于 `collections/rigs.json`，由无损精灵图集 `payloads/<sha256>.webp`、骨骼与运动学定义 `entries/<id>/<rev>/rig.json` 及四姿态接缝质检板 `qa/rigs/<id>_poses.jpg` 组成，直接由 `opl-autocast` 的 `drawArticulatedRig` 驱动齿轮反转啮合、惯性都柱摆动、龙口吐丸滑落或深海触腕波浪摆动。 |
| **4. 历史冻结拼盘（仅限原集）** | `composite_platter` | `exact_source_episode_only` | 早期将 3–5 件不同道具烘焙进单图的复合贴片，由 `collections/curation.json` 冻结为仅限原集高重合场景（全子句高匹配）使用；日常检索 `--reuse-safe` 默认自动过滤，可通过 `tools/decompose_platter.py` 拆解提取物理独立子岛。 |

## 可拼接舞台组合（`collections/assemblies.json`）

多件 `atomic_cutout`、`modular_part` 与 `articulated_rig` 可通过 `schemas/assembly.schema.json` 声明无损逻辑槽位组合（`slots[]`），在不烘焙死静态像素的前提下拼出完整实验台、船舰或东西方工艺对照场景，由渲染引擎 `drawComposableAssembly` 动态挂载并独立驱动各子部件动画。

## 标准生产与审计工具链

```bash
# 1. 仅检索零污染安全可复用资产（自动排除历史三合一拼盘）
python3 tools/query_assets.py --reuse-safe --query 青铜

# 2. 查看全部多部件可动骨架组件、1:1 叠化对与可拼接组合
python3 tools/query_assets.py --rigs
python3 tools/query_assets.py --morph-pairs
python3 tools/query_assets.py --assemblies

# 3. 审计单集口播稿与现有素材库契合度，输出复用清单与本集专属新素材制作计划
python3 tools/audit_episode_fitness.py --narration /path/to/preproduction/narration.json

# 4. 打包新制作的原子纸件、1:1 叠化对或多部件可动骨架（自动消溢色、无损 WebP 回读校验与三底色/四姿态质检板生成）
python3 tools/pack_papercut_asset.py --spec /path/to/pack_spec.json

# 5. 从物理分离的历史复合贴片中无损拆解独立单主体原子纸件
python3 tools/decompose_platter.py --scan
```
