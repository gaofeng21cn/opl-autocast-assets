# 文档索引 · Documentation Index

- [四层可拼接与可动骨架剪纸资产体系](composable-rigs-and-assemblies.md)：`atomic_cutout`、`morph_pair`、`articulated_rig` 与历史拼盘隔离机制，以及单集契合度审计与打包工具链。
- [素材覆盖与十二学科分类清单](asset-coverage.md)：十二大跨学科分类、可动机械/生物骨架组件、1:1 锁轮廓叠化对与无词配乐总览。
- [内容寻址存储与项目导入](media-storage.md)：`payloads/<sha256>.webp`、`entries/<id>/<rev>/rig.json`、工程暂存与私有角色叠加层挂载机制。
- [治理、三底色/四姿态质检与许可边界](governance-and-review.md)：零溢色三底色审片、多姿态关节接缝质检、Apache-2.0 代码授权与私有作者形象隔离规则。

## 维护与校验

```bash
python3 tools/verify_catalog.py
python3 tools/query_assets.py --verify
python3 tools/query_assets.py --reuse-safe
python3 -m unittest discover -s tests -v
```
