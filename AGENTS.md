# OPL AutoCast Assets (`opl-autocast-assets`)

通用跨学科科普与人文叙事 **2.5D 立体剪纸剧场 (`papercut_theatre`)** 公开素材库（`opl.package.v2` 扩展包）。

## 维护准则

- **内容寻址与无损透明红线**：所有剪纸纸件统一按 `payloads/<sha256>.webp` 无损 RGBA 存储，配套 `entries/<asset_id>/<revision>/` 元数据与 `qa/boards/<asset_id>_qa.jpg` 多底色零溢色质检板。
- **公共通用边界**：公开库仅收录跨账号可复用的神话器物、文明建筑、自然地理、航海工程道具与无词剧场配乐；作者专属形象、克隆声线与私人品牌角标一律存放在各自私有工作台档案中，可通过 `--persona-overlay-dir` 或 `OPL_AUTOCAST_PERSONA_ASSETS_DIR` 在本地按需挂载。
- **提交前校验**：每次增补或修订素材后，必须运行 `python3 tools/verify_catalog.py` 与 `python3 -m unittest discover -s tests -v` 并确保全部通过。
