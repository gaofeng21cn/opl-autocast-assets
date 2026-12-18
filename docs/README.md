# 文档索引 · Documentation Index

- [素材覆盖与分类清单](asset-coverage.md)：五大分类、46 件无损立体剪纸原件、1:1 锁轮廓叠化对与无词配乐总览。
- [内容寻址存储与项目导入](media-storage.md)：`payloads/<sha256>.webp` 内容寻址布局、工程暂存与私有角色叠加层挂载机制。
- [治理、三底色质检与许可边界](governance-and-review.md)：零品红溢色三底色审片标准、Apache-2.0 代码授权与私有作者形象隔离规则。

## 维护与校验

```bash
python3 tools/verify_catalog.py
python3 tools/query_assets.py --verify
python3 -m unittest discover -s tests -v
```
