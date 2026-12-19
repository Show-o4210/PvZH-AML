# PVZH 教程

> **旧章节目录**　先读[新版任务地图](../MAP.md)。04、05、06、13、14 转到新知识与教程。其余按原版本查阅。请先核对[工程、音频与组件风险](../guides/tool-safety.md)和[存档保护](../guides/save-safety.md)。

00–27 章按原版数据、资源制作、运行时、手机工作台与离线游玩组织。章节里的示例脚本和数据可从相应教程进入。工具安装、接口和构建步骤以各工具自己的 README 为入口。

| 想做什么 | 入口 |
| --- | --- |
| 第一次制作 Mod | [前言](前言.md) · [工具链](01.工具链介绍/README.md) · [独立基础示例](08-basic-mod-walkthrough.md) |
| 保存卡牌、编辑音频 | [卡牌组件与局部编辑](../knowledge/cards/roundtrip.md) · [检查媒体引用和区块](../knowledge/audio/repack.md) |
| 写卡牌文本、插图标、创建可点击的蓝字 | [第 24 章第 09 篇](24.启动器工作台与手机编辑/09.卡牌文本与自定义蓝字.md) |
| 手机编辑与分版本验收 | [第 24 章](24.启动器工作台与手机编辑/README.md) · [版本能力与验收](24.启动器工作台与手机编辑/05.当前版本能力.md) |
| 查工具、资源和旧专题 | [Library 首页](../README.md) · [总索引](../文档总索引.md) |

## 内容导航

| 章节 | 内容 |
| --- | --- |
| [00. 游戏介绍](00.游戏介绍/README.md) | 引擎版本、资源目录与入门避坑 |
| [01. 工具链介绍](01.工具链介绍/README.md) | AssetStudio、UABEA、Unity、移动端及社区工具 |
| [02. 卡牌数据说明](02.卡牌数据说明/README.md) | 卡牌 JSON、组件结构、技能逻辑树与复制模板 |
| [03. 本地化说明](03.本地化说明/README.md) | 本地化文件、共享标记、批量翻译与名称同步、文言中文包实战及验收边界 |
| [04. 贴图简单修改](../guides/graphics/textures.md) | 贴图定位、导出、替换、尺寸与格式 |
| [05. 贴图中级修改](../knowledge/assets/references.md) | A/B 包、指针重定向、节点插入与异常排查 |
| [06. 动画修改](../knowledge/animation/clip.md) | Unity 2D 动画、动作重定向与实战分析 |
| [07. 音频修改](07.音频修改/README.md) | 音频定位、WEM/SoundBank 替换、BGM 提取编排与动态核对 |
| [08. 加入新组件：视频](08.加入新组件-视频/README.md) | VideoPlayer 注入、PPtr 重绑与网格处理 |
| [09. 关卡修改](09.关卡修改/README.md) | 关卡 JSON、剧情事件及可视化编辑 |
| [10. 卡组与 AI 构筑修改](10.卡组与AI构筑修改/README.md) | 卡组结构、AI 构筑与本地调试 |
| [11. 静态高级实战](11.静态高级实战/README.md) | `libil2cpp.so` 静态 Patch 与本地卡库合并 |
| [12. 静态高级实战 2](12.静态高级实战2/README.md) | Mod Base 能力扩展、Grant 赋甲与 UI 双轨 |
| [13. 贴图资源拼接](../guides/graphics/sprites.md) | Unity 2D 部件还原、idle 首帧拼接与批量 Python 脚本 |
| [14. 动画资源提取](../guides/graphics/animation.md) | AnimationClip 离线还原、固定画布渲染、MP4/MOV 与批量提取 |
| [15. 动态运行时初探](15.动态运行时初探/README.md) | Frida 动态插桩、IL2CPP 符号映射与双轨 Hook 基础 |
| [16. 免 Root 移动端落地](16.免Root移动端落地/README.md) | Frida Gadget 嵌入、Smali 启动劫持与长期签名规范 |
| [17. Unity 引擎动态交互](17.Unity引擎动态交互/README.md) | Unity 线程安全、UnitySynchronizationContext 调度实战 |
| [18. 现代原生浮窗 UI 混合开发](18.现代原生浮窗UI混合开发/README.md) | 原生浮窗架构、防渲染转圈死锁与高版本滚动条避坑 |
| [19. 良性 Mod 实战：离线卡组分享](19.良性Mod实战-离线卡组分享/README.md) | PVZH1 协议设计、卡牌合规校验与原生持久化实战 |
| [20. 工程体验跃迁：资源门卫与教程跳过](20.工程体验跃迁-资源门卫与教程跳过/README.md) | Pre-Unity资源门卫、全量资源与FTUE、原版／mod2必选切换及交付校验 |
| [21. 语义调试与技能扩展实战](21.语义调试与技能扩展实战/README.md) | 无坐标测试、缓存与Gadget合同、效果所有权、History／动画、R19验收、第四批组合动作、全局实验能力与冷启动许可 |
| [22. 自然语言原版制卡](22.自然语言原版制卡/README.md) | 原版知识索引、AI计划合同、确定性编译、DeepSeek评测与后续UI／hook边界 |
| [23. 卡牌身份与资源映射](23.卡牌身份与资源映射/README.md) | GUID／prefabName／中文Key、Manifest与Bundle内部资产、历史R9新卡复用原版资源、累计编辑与真机证据 |
| [24. 启动器工作台与手机编辑](24.启动器工作台与手机编辑/README.md) | 手动制卡、文本与蓝字、外观、AI、分版本验收、排障及 PVZH-UABE 历史原型 |
| [25. 游戏语言资源与双包分发](25.游戏语言资源与双包分发/README.md) | 越南语资源复拷、官方 11066、全量与标准包首装和覆盖 |
| [26. Unity 整卡调色的依赖排查](26.Unity整卡调色的依赖排查/README.md) | 共享动画、外部 Sprite、ETC2 预算、材质，以及测试卡表触发牌组清理 |
| [27. 离线游玩与本地账号](27.离线游玩与本地账号/游玩指南.md) | 玩家选择进度先读[存档保护](../guides/save-safety.md)。开发者另查 [R3-48 历史实验](27.离线游玩与本地账号/README.md)。 |

## 历史教程

按文章对应的游戏版本和工具版本阅读，原始素材和研究笔记见[旧参考资源](../资源/旧参考/)。

- [Unity 2D AssetBundle 修改](历史教程/Unity_2D_AssetBundle_Modding_Guide.md)
- [PVZH 增加新资源 v2](<历史教程/PVZH-增加新资源办法 v2.md>)
- [增加新资源注解](<历史教程/PVZH-增加新资源办法 注解.md>)
- [视频接入教程](历史教程/视频接入教程.md)
