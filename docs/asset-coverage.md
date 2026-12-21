# 素材覆盖与十二学科分类清单

`opl-autocast-assets` 围绕跨学科科普与人文历史 **2.5D 立体剪纸剧场 (`papercut_theatre`)** 组织公开可复用素材。自 `v0.19.0`（`taxonomy.v2`）起，库内目录扩展为 **12 大跨学科标准分类**（完整兼容早期 5 大分类 ID），并显式区分可直接跨集复用的原子纸件/可动骨架（`--reuse-safe`）与仅限原集高匹配场景使用的早期复合贴片（`composite_platter`）。

## 十二大分类与代表资产

| 分类 ID | 名称 | 代表原件、叠化对与可动骨架组件 |
| --- | --- | --- |
| `mythology_antiquity` | 神话传说与古典器物 | **可动骨架** `architeuthis_kraken_giant_squid_rig_v1`（北欧海怪克拉肯与深海大王乌贼五部件独立触腕骨架）；**1:1 叠化对** `pandora_pithos_closed` / `pandora_pithos_hope`（`0.9973 IoU`）；普罗米修斯圣火炬、雅典娜猫头鹰卷轴、阿波罗金里拉琴、美杜莎镜盾、特洛伊木马 |
| `archaeology_material_evidence` | 考古现场与物证微痕 | **1:1 叠化对** `lycurgus_dichroic_cup_emerald_front` / `lycurgus_dichroic_cup_ruby_backlit`（古罗马莱库格斯双色玻璃笼杯，`1.0000 IoU`）；**单主体原子纸件** `goujian_bimetallic_diamond_bronze_sword`（越王勾践双金属菱形暗格青铜剑）、`rapa_nui_walking_moai_monolith`（复活节岛红石冠摩艾巨石像）、`mycenaean_linear_b_clay_tablet_atomic`（迈锡尼线形文字 B 泥板） |
| `mechanisms_artifacts` | 工程机械与精密仪器 | **可动骨架** `antikythera_bronze_gear_computer_rig_v1`（安提基特拉三齿轮啮合与日食指针计算机骨架）、`zhang_heng_seismoscope_pendulum_rig_v1`（东汉张衡候风地动仪都柱惯性摆与龙口吐丸七节点可动机关）、`european_barber_surgeon_striped_pole_atomic`（单主体三色旋转灯柱），以及航海经度钟、雅卡尔提花机等科技史纸件 |
| `civilization_architecture` | 古典建筑与城市地标 | 克诺索斯王宫壁画、乌鲁克伊什塔尔城门、两河塔庙、埃及尼罗河塔门、防震木笼建筑与历史城市基础设施纸件 |
| `linguistics_epigraphy` | 语言文字与碑铭文献 | 贝希斯敦铭文、赫梯楔形泥板、训民正音发音器官木刻、帕尼尼梵语语音网格、印加结绳与碑刻文献纸件 |
| `maritime_oceanography` | 航海舟船与深海洋流 | 南岛语族舷外浮木独木舟与星盘、阿拉伯三角帆船、飞剪船与跨洋航线舟船组件 |
| `astronomy_calendars` | 天文历法与星穹演化 | 岁差星盘、六十进制日晷、沙罗周期刻度盘与超新星观测天象纸件 |
| `cosmos_nature` | 自然地理与地质生态 | 混沌到秩序星旋、圣托里尼破火山口与海啸、`north_american_willow_hoop_beaver_pelt_atomic`（柳木圆框北美河狸毛皮单主体纸件）、极地海冰植物标本 |
| `botany_agronomy_foodways` | 植物驯化与饮食香料 | 作物驯化标本、香料贸易果实、发酵陶器的单主体原子纸件扩展槽位 |
| `historical_characters_creatures` | 历史群像与神兽骨架 | 通用工匠/水手/书吏群像与神话瑞兽、古生物多关节可动骨架扩展分类 |
| `modular_rig_components` | 通用可拼接底座与机关零件 | 标准展台底座、可替换船帆/指针/秤盘与铰接折页模块化零件 |
| `stage_props_audio` | 剧场舞台道具与无词声音 | `classical_myth_papercut_v1.wav`（48 kHz 立体声可无缝循环的古典竖琴与里拉琴纸剧场无词配乐） |

## 常用检索命令

```bash
# 查看全库统计与资产类型分布
python3 tools/query_assets.py --verify

# 检索通用安全可复用资产（排除复合拼盘）
python3 tools/query_assets.py --reuse-safe --category archaeology_material_evidence

# 检索可动骨架组件或 1:1 锁轮廓叠化对
python3 tools/query_assets.py --rigs
python3 tools/query_assets.py --morph-pairs
```
