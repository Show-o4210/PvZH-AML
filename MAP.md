# PVZH-Library 2.0 任务地图

按任务选一行，先读第一个链接。图形、卡牌读写与文案、音频回包、界面语言和离线启动已有专项知识页。旧资料按版本引用。判断工具能力时核对对应实现和验证范围。

## 贴图与动画

| 任务 | 首读 | 需要动手时 |
|---|---|---|
| 提取 Sprite、区分原矩形与实际纹理 | [矩形与像素](knowledge/assets/rect.md) | [贴图操作](guides/graphics/textures.md) |
| 修复非对称裁剪、轴心偏移与遮挡 | [Pivot 与裁剪](knowledge/assets/pivot.md) | [拼接角色](guides/graphics/sprites.md) |
| 判断图集旋转、UV、Tight Mesh 的适用限制 | [图集边界](knowledge/assets/atlas.md) | 遇不支持的格式先停下 |
| 替换贴图、查找跨包引用 | [资源依赖](knowledge/assets/references.md) | 核对写回与重开 |
| 收藏白图或改属性后图案不符 | [模板与图集](knowledge/assets/references.md#collection) | [取图和创建卡面](knowledge/animation/support.md#collection-view) |
| 计算父子矩阵、翻转与世界坐标 | [Transform 层级](knowledge/animation/matrix.md) | 先核对坐标系 |
| 读 AnimationClip、关键帧和 Sprite 切换 | [片段与时间](knowledge/animation/clip.md) | [动画操作](guides/graphics/animation.md) |
| 排查显隐、层序和渲染偏差 | [绘制顺序](knowledge/animation/render.md) | 分开验姿态与成图 |
| 比较 AM 和 Python 的提取、预览与写回 | [能力边界](knowledge/animation/support.md) | 只采信相应版本与样本 |

## 制作与排障

| 任务 | 首读 | 旧版参考与限制 |
|---|---|---|
| 卡牌工程覆盖、改号、组件保存 | [模型往返与局部编辑](knowledge/cards/roundtrip.md) | [工程保护](guides/tool-safety.md) · [桌面编辑器](tools/card-editor/README.md) |
| 存档排障、离线启动与切档 | [保护进度](guides/save-safety.md) | [分段与首启](knowledge/saves/offline.md)，[玩家指南](Library-docs/27.离线游玩与本地账号/游玩指南.md)按旧版界面阅读 |
| 从原包制作 Mod、查加载顺序 | [独立基础示例](Library-docs/08-basic-mod-walkthrough.md) | [身份与加载](agents/14-card-identity-and-assets.md)按原包与活动清单复核 |
| 调查卡牌技能与原版语义 | [Fighter 与场景](agents/02-fighters-and-board-abilities.md) | [语义测试](agents/11-semantic-testing-and-evidence.md)，不要照抄旧组件名 |
| 修改任务或 AI 牌组 | [关卡索引](Library-docs/09.关卡修改/INDEX.md) | 英雄说明键、构筑数量和出牌条件需另核 |
| 提取银行、替换媒体、检查 HIRC 引用 | [BNK 结构与回包](knowledge/audio/repack.md) | [音频工具](tools/audio-tool/README.md) · [第 07 章](Library-docs/07.音频修改/README.md) |
| 使用纸片人 | [输出风险](guides/tool-safety.md) | [实验原型](tools/auto-paper-doll/README.md)仍需验证完整引用 |
| 编辑卡牌文字、生成来源和蓝字 | [引用与效果](knowledge/cards/text.md) | [文本格式](Library-docs/03.本地化说明/README.md)与[编辑步骤](Library-docs/24.启动器工作台与手机编辑/09.卡牌文本与自定义蓝字.md)限所列版本 |
| 排查缺译、回退和界面截断 | [语言与实际显示](knowledge/localization/display.md) | [匿名对照](reference/am-observations.md#text) |

## 启动器与历史

- 启动器故障先看[排障](Library-docs/24.启动器工作台与手机编辑/06.故障排查与避坑.md)。[版本记录](Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md)主体截至 v6 与 R3-57，后续能力查对应候选，不能从旧记录推出。
- 查尚未迁移的历史知识，请从[旧章节目录](Library-docs/README.md)按题定位。[历史验证](agents/README.md#证据如何使用)仅对当时版本有效。[文档总索引](文档总索引.md)供穷举查询。
- 维护知识时读[登记与检查](agents/knowledge.md)，按 ID 查[主题索引](reference/topics.json)。工具与案例沿用本项目 README、许可及嵌套规则。
