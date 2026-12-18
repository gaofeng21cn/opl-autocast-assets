# 素材覆盖与分类清单

`opl-autocast-assets` 围绕跨学科科普与人文历史 **2.5D 立体剪纸剧场 (`papercut_theatre`)** 组织公开可复用素材，按 `collections/taxonomy.json` 划分为五大标准类别：

| 分类 ID | 名称 | 代表原件与典型场景 |
| --- | --- | --- |
| `mythology_antiquity` | 神话传说与古典器物 | 普罗米修斯圣火炬、潘多拉封口/微光陶瓮（`0.9973 IoU` 锁轮廓 1:1 叠化对）、雅典娜猫头鹰卷轴、阿波罗金里拉琴、美杜莎镜盾、特洛伊木马、北欧世界树、玛阿特羽毛天平 |
| `civilization_architecture` | 古典建筑与文献地标 | 克诺索斯双刃斧公牛壁画、线形文字 B 泥板封印、乌鲁克伊什塔尔城门与雪松碑、两河流域塔庙与大洪水泥板、埃及尼罗河塔门、腓尼基雪松船与纸草卷、茶马古道紧压茶马帮、新石器滤陶奶酪轮、靛蓝发酵缸与蓝印花布竹架 |
| `cosmos_nature` | 自然地理与天体演化 | 混沌到秩序星旋、圣托里尼破火山口与海啸、安第斯马铃薯与番薯竹篮、梯田辣椒与青花碗、番茄藤与锡盘红酱、地中海骨螺与推罗紫长袍、刺梨仙人掌胭脂虫与猩红军礼服 |
| `mechanisms_artifacts` | 工程机械与交通器物 | 印度洋季风三角帆船与罗盘、马尼拉大帆船与波托西银币、广州飞剪船与茶箱、大西洋咸鳕鱼桶与纵帆船、阿佩尔密封玻璃罐与柑橘酸菜、摩卡烘焙咖啡壶、桑蚕木织机与竹手杖、珍妮纺纱机与印度印花棉布、亚麻羊毛纺锤与尼龙降落伞 |
| `stage_props_audio` | 剧场舞台道具与无词配乐 | `classical_myth_papercut_v1.wav`（48 kHz 立体声可无缝循环的古典竖琴与里拉琴纸剧场无词背景音乐，支持任意长片 `-stream_loop -1` 侧链闪避混音） |

实时精确清单可通过以下命令检索：

```bash
python3 tools/query_assets.py --json
python3 tools/query_assets.py --category mythology_antiquity
python3 tools/query_assets.py --query 陶瓮
```
