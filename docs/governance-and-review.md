# 治理、三底色/四姿态质检与许可边界

## 视觉与运动学质检硬门槛

入库 `opl-autocast-assets` 的每件 2.5D 立体剪纸资产均须通过四项硬门槛：

- **单主体原子化或显式分件（禁止新增多物粘死拼盘）**：`tools/pack_papercut_asset.py` 默认开启连通域多主体拦截（`reject_multi_platter=True`），单张 `atomic_cutout` 仅表达单一清晰器物；多部件机械、船舰或生物必须拆分为 `articulated_rig` 或 `modular_part`。
- **零溢色与内孔全透（三底色审看）**：生成底色与内闭合孔洞完全消溢色抠除，输出无损 WebP 并通过 RGBA 逐字节回读校验，在 `qa/boards/<asset_id>_qa.jpg`（象牙白 / 深松石绿 / 暗胡桃木）上无任何白边或品红彩边。
- **1:1 锁轮廓叠化一致性**：成对状态演变素材（`collections/morph-pairs.json`）实测外轮廓 Alpha `IoU >= 0.90`（推荐 `>= 0.95`），确保原位平滑叠化零重影。
- **多姿态关节接缝质检**：每件 `articulated_rig` 必须输出 `qa/rigs/<asset_id>_poses.jpg` 四时刻运动采样板（含枢轴红点叠加帧），验证旋转、摆动与铰接打开全程不脱臼、不穿模。

## 许可与隐私边界

- 仓库检索/打包/审计/校验工具代码、JSON Schema 与文档采用 [Apache License 2.0](../LICENSE)；各媒体原件遵循其记录的来源与复用说明（详见 [NOTICE](../NOTICE)）。
- **私有形象隔离**：作者个人或特定频道专属纸偶、授权参考声线与品牌角标均由创作者各自的私有工作台档案保管，`tools/verify_catalog.py` 自动执行全库隐私词与本地绝对路径零泄漏扫描。
