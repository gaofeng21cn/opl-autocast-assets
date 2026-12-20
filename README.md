<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-autocast-assets-logo-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-autocast-assets-logo.webp" />
    <img src="assets/branding/opl-autocast-assets-logo.webp" alt="OPL AutoCast Assets logo" width="132" decoding="async" />
  </picture>
</p>

<p align="center"><a href="./README.en.md">English</a> | <strong>中文</strong></p>

<h1 align="center">OPL AutoCast Assets</h1>

<p align="center"><strong>为通识科普、神话文明与工程博物动画准备立体剪纸器物、地标与剧场声音。</strong></p>

OPL AutoCast Assets 是面向跨学科通识创作者、教育工作者与人文叙事作者的公开 **2.5D 立体剪纸剧场 (`papercut_theatre`)** 素材库，也是 [OPL AutoCast](https://github.com/gaofeng21cn/opl-autocast) 的官方配套资源包。库内收录经多底色零溢色质检的无损 RGBA 透明卡纸原件、锁轮廓 1:1 状态叠化对以及无缝循环无词剧场配乐，帮助你从现成的高精度纸件起步，把精力放在考据与叙事上。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/opl-autocast-assets-overview-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/opl-autocast-assets-overview.webp" />
    <img src="assets/branding/opl-autocast-assets-overview.webp" alt="OPL AutoCast Assets 素材库架构总览" width="100%" decoding="async" loading="lazy" />
  </picture>
</p>

| 1:1 锁轮廓状态叠化（潘多拉大陶瓮） | 古典文明与考古器物（克诺索斯壁画） | 远洋航线与物种交换（马尼拉大帆船） |
| :---: | :---: | :---: |
| ![潘多拉封口陶瓮三底色质检板](assets/showcase/pandora_pithos_closed_qa.webp) | ![克诺索斯双刃斧与跳牛壁画质检板](assets/showcase/knossos_labrys_bull_fresco_qa.webp) | ![马尼拉大帆船与波托西银币质检板](assets/showcase/manila_galleon_potosi_silver_pesos_qa.webp) |
| `0.9973 IoU` 外轮廓锁定原位叠化 | 内闭合孔洞消溢色无损透明 WebP | 三底色（象牙白 / 深青 / 暗木）零彩边验证 |

[素材覆盖与分类清单](docs/asset-coverage.md) · [内容寻址存储与导入](docs/media-storage.md) · [治理与审看边界](docs/governance-and-review.md)

## 这里有什么

公开库按 `collections/taxonomy.json` 组织可检索条目，每件原件均以 `payloads/<sha256>.webp` 内容寻址存储，精确版本与实时数量以 `python3 tools/query_assets.py` 为准。

| 分类 | 代表原件与叙事用途 |
| --- | --- |
| **神话传说与古典器物** (`mythology_antiquity`) | 普罗米修斯圣火炬、潘多拉封口/微光陶瓮（`1:1` 叠化对）、雅典娜猫头鹰卷轴、阿波罗金里拉琴、美杜莎镜盾、特洛伊木马、北欧世界树、玛阿特羽毛天平 |
| **古典建筑与文献地标** (`civilization_architecture`) | 克诺索斯王宫壁画、线形文字 B 泥板封印、乌鲁克伊什塔尔城门、两河塔庙与大洪水泥板、埃及尼罗河塔门、腓尼基雪松船、茶马古道马帮、新石器滤陶奶酪、靛蓝染缸与蓝印花布晾架、威尼斯丝绒与梭芯蕾丝禁奢令、维多利亚翡翠绿舞裙与鲸须胸衣、苏美尔空心泥球与吕底亚狮币符木、威尼斯复式账本与郁金香股权契约、北宋交子雕版与银元宝戥子秤 |
| **自然地理与天体演化** (`cosmos_nature`) | 混沌星旋、圣托里尼破火山口与海啸、安第斯块茎竹篮、梯田辣椒与青花碗、番茄藤与锡盘红酱、推罗骨螺与帝王紫长袍、仙人掌胭脂虫与猩红礼服、北美河狸毛皮与毡帽 |
| **工程机械与交通器物** (`mechanisms_artifacts`) | 印度洋季风三角帆船与罗盘、马尼拉大帆船、广州飞剪船与茶箱、大西洋咸鳕鱼纵帆船、阿佩尔密封罐与柑橘酸菜、摩卡烘焙咖啡壶、桑蚕木织机与空心竹杖、珍妮纺纱机与印花棉布、亚麻羊毛纺锤与尼龙降落伞、卡其战壕风衣与立体迷彩盔、雅卡尔穿孔纸卡提花机、脚踏缝纫机与跨洋成衣集装箱、巴比伦六十进制日晷与十进制台钟、中世纪冠轮擒纵钟塔与怀表、哈里森航海经度钟与蒸汽火车时区钟 |
| **剧场舞台道具与无词配乐** (`stage_props_audio`) | `classical_myth_papercut_v1.wav`（48 kHz 立体声无缝循环古典竖琴与里拉琴无词配乐，适配任意时长侧链闪避混音） |

## 开始使用

### 随 OPL AutoCast 使用

在 OPL 软件中心安装 **OPL AutoCast** 时会自动关联本素材包：

```bash
opl pack install opl-autocast --json
```

### 独立检索、校验与导入单集工程

需要 Python 3.10 或更新版本：

```bash
# 按关键词或分类检索
python3 tools/query_assets.py --query 陶瓮
python3 tools/query_assets.py --category civilization_architecture --limit 5

# 全量校验 SHA-256 无损原件与目录完整性
python3 tools/query_assets.py --verify
python3 tools/verify_catalog.py

# 一键将选中剪纸原件与质检回执导入单集动画工程
python3 tools/query_assets.py \
  --stage-to-project /path/to/episode_project \
  --asset-id pandora_pithos_closed \
  --asset-id pandora_pithos_hope
```

## 进一步了解

- [文档索引](docs/README.md)：完整文档导航与日常维护验证入口。
- [素材覆盖与分类清单](docs/asset-coverage.md)：五大分类、代表纸件与检索示例。
- [内容寻址存储与项目导入](docs/media-storage.md)：SHA-256 内容寻址布局与本地私有角色叠加层（`OPL_AUTOCAST_PERSONA_ASSETS_DIR`）。
- [治理、三底色质检与许可边界](docs/governance-and-review.md)：零溢色质检标准与公共/私有资产边界。

## 许可与来源

原创检索校验代码、契约与文档采用 [Apache-2.0](LICENSE)。媒体原件按各自记录的版本与复用范围使用，详见 [NOTICE](NOTICE)。

公开库仅提供通用跨学科素材；创作者专属主讲人纸偶、授权声线与私人品牌包由各自的私有作者档案独立保管。
