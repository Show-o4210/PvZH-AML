# PVZH-Library 更新记录

## Library 2.0 · 2026-12-20

本次更新整理了公开工具、教程和验证记录。[按任务找资料](MAP.md) · [中文入门](Library-docs/前言.md) · [维护与贡献](agents/knowledge.md)

- **知识导航**　13 篇正式主题各有稳定 ID、适用范围和证据。新增[机器索引](reference/topics.json)、反向引用、旧章节映射与本地链接检查。[Agent 入口](AGENTS.md)和[历史教程](Library-docs/README.md)保留分工。旧文章中的版本记录只代表当时的条件。
- **编辑与恢复**　桌面工程防止同名覆盖、改号冲突和写入失败时丢卡。克隆脚本拒绝已有目标及路径别名。排障先[保护存档](guides/save-safety.md)。
- **卡牌组件**　已有卡从原始副本局部更新。旧模型在 650 张卡中有 290 张丢根组件，修复后同一批卡两轮[结构比较](knowledge/cards/roundtrip.md)均无差异。导出时核对卡表和无关 Unity 对象。
- **音频**　[BNK 回包](knowledge/audio/repack.md)保留未改区块，阻止未经验证的混合银行编辑。每次构建只使用本轮转换结果，变长替换限已确认独立的特定布局。
- **图形与动画**　[Sprite 拼接](guides/graphics/sprites.md)共用轴心和裁剪坐标换算。[动画装配](guides/graphics/animation.md)区分原始时间与预览采样，核对父子矩阵、跨文件引用、显隐和层序。保留旧脚本入口。
- **AM 技术记录**　补充[文本与蓝字](knowledge/cards/text.md)、[本地化显示](knowledge/localization/display.md)、[离线首启与读档](knowledge/saves/offline.md)和[收藏美术映射](knowledge/assets/references.md#collection)的版本对照与反例。

### 验证范围

桌面回归覆盖合成输入、卡表、离屏界面、工程重开和 UnityFS 读写。音频另有三份媒体银行的结构对照。未重新验证全部旧教程、原引擎对局或播放。跨银行变长、未知组件的引擎语义与不同设备的实际表现仍需独立证据。
