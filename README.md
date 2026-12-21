<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-autocast-assets-logo-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-autocast-assets-logo.webp" />
    <img src="assets/branding/opl-autocast-assets-logo.webp" alt="OPL AutoCast Assets logo" width="132" decoding="async" />
  </picture>
</p>

<p align="center"><a href="./README.en.md">English</a> | <strong>中文</strong></p>

<h1 align="center">OPL AutoCast Assets</h1>

<p align="center"><strong>面向通识科普、考古物证、神话文明与工程博物动画的四层可拼接与可动骨架立体剪纸资产库。</strong></p>

OPL AutoCast Assets（`v1.1.0`）是 [OPL AutoCast](https://github.com/gaofeng21cn/opl-autocast) 的官方配套公开 **2.5D 立体剪纸剧场 (`papercut_theatre`)** 资源库（共收录 **534 件**无损 32-bit RGBA 立体剪纸原件与无词剧场配乐，其中 **445 件**为零跨集污染的可拼接/骨骼/原子纸件：**114 套**可动骨架与机械机关组件、**105 组** `1:1` 锁轮廓双态叠化对共 **210 件**、**121 件**单主体原子纸件，覆盖全部 **12 大跨学科门类**）。仓库采用**四层可拼接与可动骨架资产体系**：以**单主体原子纸件 (`atomic_cutout`)**、**1:1 锁轮廓状态叠化对 (`morph_pair`)**、**多部件可动骨架/机械机关组件 (`articulated_rig`)** 与**槽位动态拼装组合 (`composable_assembly`)** 为核心，严格贯彻**“契合才复用、设计即可拼接与做骨骼动画、绝不为凑复用而勉强使用不合适素材”**的制作准则。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-autocast-assets-overview-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-autocast-assets-overview.webp" />
    <img src="assets/branding/opl-autocast-assets-overview.webp" alt="OPL AutoCast Assets 素材库架构总览" width="100%" decoding="async" loading="lazy" />
  </picture>
</p>

| 多部件可动机械骨架（张衡候风地动仪） | 多关节生物骨架（北欧海怪与大王乌贼） | 1:1 锁轮廓光学叠化（莱库格斯双色笼杯） |
| :---: | :---: | :---: |
| ![张衡候风地动仪四姿态质检板](assets/showcase/zhang_heng_seismoscope_pendulum_rig_v1_poses.webp) | ![北欧海怪大王乌贼四姿态质检板](assets/showcase/architeuthis_kraken_giant_squid_rig_v1_poses.webp) | ![莱库格斯双色笼杯宝石红态三底色质检板](assets/showcase/lycurgus_dichroic_cup_ruby_backlit_qa.webp) |
| 都柱惯性摆 + 机发龙首 + 落丸入蟾蜍四姿态 | 独立四触腕相位波浪摆动零裂隙 | 正光翡翠绿 → 背光宝石红 `1.0000 IoU` 锁轮廓 |

[四层可拼接与骨架体系](docs/composable-rigs-and-assemblies.md) · [十二学科分类清单](docs/asset-coverage.md) · [内容寻址存储与导入](docs/media-storage.md) · [治理与质检边界](docs/governance-and-review.md)

## 四层资产架构与目录构成

公开库通过 `collections/` 结构化索引组织全部资产，每件无损 32-bit RGBA WebP 原件均以 `payloads/<sha256>.webp` 内容寻址存储：

| 资产层级 | 索引与契约文件 | 设计定位与动画用途 |
| --- | --- | --- |
| **多部件可动骨架组件** (`articulated_rig`) | `collections/rigs.json` · `schemas/articulated-rig.schema.json` | 含分层零件图集与 `rig.json` 枢轴骨骼树（如安提基特拉三齿轮计算机、张衡候风地动仪、克拉肯大王乌贼），在舞台上直接执行连续啮合旋转、阻尼摆动、铰接开合与触腕波动。 |
| **1:1 锁轮廓状态叠化对** (`morph_pair_member`) | `collections/morph-pairs.json` | 共享联合画幅并实测外轮廓 `IoU >= 0.99`（如潘多拉封口/微光陶瓮、莱库格斯双色玻璃笼杯），支撑高潮镜头丝滑原位蜕变。 |
| **单主体原子纸件与模块零件** (`atomic_cutout` / `modular_part`) | `collections/curation.json` · `collections/assemblies.json` | 单图仅表达单一纯粹器物（如越王勾践剑、复活节岛摩艾巨石像、迈锡尼线形文字 B 泥板），带标准锚点，可跨集无污染自由拼装。 |
| **历史复合贴片隔离层** (`composite_platter`) | `collections/curation.json` (`exact_source_episode_only`) | 早期多物件合图贴片被显式冻结为仅限原集高重合场景使用，`--reuse-safe` 与 `audit_episode_fitness.py` 默认拦截跨题材误用。 |

## 快速检索、契合度审计与打包入库

需要 Python 3.10 或更新版本：

```bash
# 1. 检索零污染安全可复用资产、可动骨架与 1:1 叠化对
python3 tools/query_assets.py --reuse-safe --query 青铜
python3 tools/query_assets.py --rigs
python3 tools/query_assets.py --morph-pairs
python3 tools/query_assets.py --assemblies

# 2. 单集分镜/口播稿契合度审计（杜绝凑数复用，自动生成本集专属新素材制作清单）
python3 tools/audit_episode_fitness.py --narration /path/to/preproduction/narration.json

# 3. 打包新制作的单主体纸件、叠化对或可动骨架组件并全量校验
python3 tools/pack_papercut_asset.py --spec /path/to/pack_spec.json
python3 tools/verify_catalog.py

# 4. 一键导入单集工程（自动携带无损 WebP、rig.json 与质检回执）
python3 tools/query_assets.py \
  --stage-to-project /path/to/episode_project \
  --asset-id antikythera_bronze_gear_computer_rig_v1 \
  --asset-id goujian_bimetallic_diamond_bronze_sword
```

## 进一步了解

- [文档索引](docs/README.md)：完整文档导航与日常维护验证入口。
- [四层可拼接与可动骨架剪纸资产体系](docs/composable-rigs-and-assemblies.md)：可拼接组件设计规范与工具链用法。
- [素材覆盖与十二学科分类清单](docs/asset-coverage.md)：十二大跨学科分类与代表资产。
- [内容寻址存储与项目导入](docs/media-storage.md)：SHA-256 内容寻址布局、`rig.json` 暂存与本地私有角色叠加层（`OPL_AUTOCAST_PERSONA_ASSETS_DIR`）。
- [治理、三底色/四姿态质检与许可边界](docs/governance-and-review.md)：零溢色与多姿态关节质检标准及公共/私有资产边界。

## 许可与来源

原创检索、打包、审计与校验代码、JSON Schema 及文档采用 [Apache-2.0](LICENSE)。媒体原件按各自记录的版本与复用范围使用，详见 [NOTICE](NOTICE)。

公开库仅提供通用跨学科素材；创作者专属主讲人纸偶、授权声线与私人品牌包由各自的私有作者档案独立保管。
