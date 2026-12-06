# PVZH-UABE · 早期 Android 卡牌 Bundle 编辑器

PVZH-UABE 是面向《植物大战僵尸：英雄》的独立 Android 制卡工具，应用显示名为 **PVZH Card Editor**。源码归档保留 Kotlin／Jetpack Compose 的导入、导出与预览流程，以及原型的变长写回实现。工具通过 Android 系统文件选择器读写用户选定的文件。早期实现的由来与验证范围见[手机制卡历史记录](../../Library-docs/24.启动器工作台与手机编辑/08.PVZH-UABE早期手机制卡原型.md)。

本归档仅供历史和实现参考。实际可用性取决于设备、游戏版本和输入文件，请以自行验证的结果为准。

## 构建与测试

准备 JDK 21、Gradle 9.5.0 和 Android SDK Platform 37。应用支持 Android 7.0（API 24）及以上，目标 API 为 36。具体配置和依赖版本见 [`app/build.gradle.kts`](app/build.gradle.kts) 与 [`gradle/libs.versions.toml`](gradle/libs.versions.toml)。用 Android Studio 打开本目录并选择本机 Gradle 9.5.0，或设置 `ANDROID_HOME` 后在本目录运行：

```sh
gradle :app:testDebugUnitTest :app:assembleDebug
```

本地调试 APK 输出到 `app/build/outputs/apk/debug/`，应用 ID 为 `com.example.pvzh_uabe.debug`，可与旧版并存。JVM 测试在运行时生成合成 Bundle。首次构建会获取 Gradle 依赖，应用自身的文件导入、预览和导出在本地完成。

2026 年 12 月 6 日的归档核验通过 `assembleDebug` 和 `testDebugUnitTest`。合成测试覆盖 UTF-8 JSON 变长与缩短、写回后重读、原始输入完整性和非目标对象的字节保持。

## 从 Bundle 导出并写回 JSON

1. 点击「选择 Bundle」，打开你有权使用的 `card_data_*` 副本。应用读取其中的 `cards` TextAsset，并提供只读的搜索和卡牌预览。
2. 在「导出 JSON」保存一份便于编辑的 JSON。用你习惯的文本编辑器修改这份文件，保留非空 JSON 对象作为根节点。
3. 点击「选择 JSON」，打开修改后的文件。导出会用这份 JSON 替换整份 `cards` 数据。
4. 在「导出新 Bundle」选择新的文件名或位置。请保留原 Bundle 供对照和恢复。导出的文件可重新导入本工具核对。

处理范围是匹配历史布局的单 CAB `card_data_*`，包含固定的 `cards` TextAsset 和 AssetBundle 对象。遇到其他资源类型、压缩方式或对象布局时，兼容性须另行验证。归档版在内存中保留当前会话的工作副本，退出前请导出结果。归档工具输出的是单个 Unity Bundle。现行 PvZH AM 的 Mod ZIP 导入、采用和游戏内验收见[手机工作台](../../Library-docs/24.启动器工作台与手机编辑/README.md)。

## 源码与许可

- `app/src/main/java/com/example/pvzh_uabe/bundle/` 包含二进制读写、UnityFS 和卡牌 TextAsset 写回。
- `app/src/main/java/com/example/pvzh_uabe/ui/` 包含文件选择、导入导出状态和预览界面。
- `app/src/test/` 包含独立的合成夹具和 JVM 测试。

归档版改用维护中的 LZ4 Java 依赖并检查解压长度。界面使用系统文件选择器和默认图标，旧工程中的内置笔记、支持链接与图片素材留在原档。 [LZ4 上游版本](https://github.com/yawkat/lz4-java/releases/tag/v1.15.0)

本目录中项目方有权授权的原创代码、测试、构建配置与随附文档采用 [GPL-3.0-or-later](COPYING)，即 GNU GPL 第 3 版或任何后续版本。Kotlin、AndroidX、LZ4 等依赖分别遵循各自的上游许可。游戏、商标、原版资源以及用户自行导入的数据保留各自权利。仓库的其他许可范围见[许可证索引](../../LICENSES.md)。
