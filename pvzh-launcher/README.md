# PvZ Heroes Advanced Modding Library

> [Library 2.0 入口](../MAP.md#启动器与历史) · [图形能力边界](../knowledge/animation/support.md)。本页所列版本是公开资料快照，不代表最新发行状态。

PVZH 启动器是《植物大战僵尸：英雄》的第三方 Android Mod 工作台。它提供 Mod 管理、关卡、卡牌和美术编辑，以及游戏资源准备等入口。手机操作和版本能力见 [v6 功能与验收](../Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md#v6)。

这里公开项目简介、界面词表、卡名和部分离线工具源码。完整客户端与 Hook 实现由独立工程维护。

早期的独立 Android 卡牌 Bundle 编辑器另见 [PVZH-UABE 历史归档](../tools/pvzh-uabe/README.md)。

## 当前开发基线

2026-12-13 · [R3-57 RC1 开发进度](../Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md#r3-57-development)。v6.1 正在准备中。先看[卡牌文本与自定义蓝字](../Library-docs/24.启动器工作台与手机编辑/09.卡牌文本与自定义蓝字.md)，或从[翻译贡献指南](i18n/r-3-57/README.md)对照中文填写英文、越南语。此前版本的游玩方式见[第 27 章](../Library-docs/27.离线游玩与本地账号/游玩指南.md)。

R3-28 RC1 的复制卡动画、原声与 WAV 编辑能力，以及旧 Mod 的编辑与对局验证范围见[开发基线与验收](../Library-docs/24.启动器工作台与手机编辑/07.R3-28-RC1动画基线.md)。

## R73 RC1 源码预览

源码预览包含 7 个原样公开的离线美术与编辑器辅助模块，以及从 R73 RC1 提取的 ZIP 校验、卡牌与关卡编辑、Unity 美术读取。PvZH AM 是面向国际版《植物大战僵尸：英雄》的非官方社区 Mod 项目。编译方法、功能范围及 EA 政策说明见[源码预览](source-preview/r73-rc1/README.md)。当前及后续公开源码预览的许可见[源码预览授权](source-preview/README.md)。

## 更新日志

[中文](releases/v6/changelog-zh.json) · [English](releases/v6/changelog-en.json)

这份历史按 R3-54 RC1 的分页方式整理至正式版 v6。每项包含版本、标题、摘要和分节正文。正式版本列出日期，随 v5.1 发布的 v5 功能用 `merged_into` 标明归属。开发候选的改动另见上方记录。

### v4 历史快照

[中文](releases/v4/changelog-zh.json) · [English](releases/v4/changelog-en.json)

## R74–R77 开发记录

R74 改进底栏、语言入口和双语更新通知。R75 在选择或重选语言时重新复制对应的游戏语言资源。R76 在 Android ARM64 上试用全量版与标准版。R77 的 Android 显示名为 **PvZH AM**，桌面图标带 **AM** 角标。大小、首次下载、覆盖安装和实机测试范围见[开发候选验收](../Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md#r74-r77-development)。

## 翻译修正

翻译来源、已知问题和 R73 RC1 编辑器采纳结果见[翻译修正交接包](translation-fixes/README.md)。

## 启动器本地化

**R3-57 RC1** · [简体中文](i18n/r-3-57/zh-CN/) · [English](i18n/r-3-57/en-US/) · [Tiếng Việt](i18n/r-3-57/vi-VN/) · [逐文件对照和投稿方法](i18n/r-3-57/README.md)

本轮补齐 377 个新增程序键。每种语言收录 6,496 个启动器键、412 个悬浮工具键、5 个共用入口键和 579 个原版卡名。另有 823 个待接入的界面候选键，单独放在 `proposed/`。英文和越南语里的空字符串留给贡献者补译。

### 历史贡献词表

| 语言 | r-2-64 RC1 | r-2-44 RC1 |
| --- | --- | --- |
| 简体中文 | [zh-CN](i18n/r-2-64/zh-CN/) | [zh-CN](i18n/r-2-44/zh-CN/) |
| English | [en-US](i18n/r-2-64/en-US/) | [en-US · 含社区修订](i18n/r-2-44/en-US/) |
| Tiếng Việt | [vi-VN](i18n/r-2-64/vi-VN/) | [vi-VN · 含社区审校稿](i18n/r-2-44/vi-VN/) |

R64 每种语言包含 `launcher/` 的 6,119 个启动器词条、`floating-tools/` 的 412 个悬浮工具词条和 5 个与启动器共用的社区入口词条，以及 `card-names.json` 中按 GUID 索引的 579 个原版卡名。启动器词条从冻结构建输入还原，并在候选 APK 的 DEX 字符串表核对。悬浮工具和卡名来自该 APK。

R44 收录参考越南语 LawnStrings 整理的文案和卡名，以及后续英越社区修订。查阅社区译稿时请使用上表的 R44 链接。R64 目录以当时的开发包为基础，保留后续社区修订。

欢迎通过 Issue 或 Pull Request 反馈。请注明语言、文件名及 JSON 键或卡牌 GUID，并保留键、`{0}` 等占位符和游戏标记。游戏本体与 Mod 自带文本使用各自的资源。许可范围见[许可证索引](../LICENSES.md)。

历史词表仍可查阅：[简体中文](i18n/zh-CN/) · [English](i18n/en-US/) · [Tiếng Việt](i18n/vi-VN/)。

## About PvZH AM

PvZH AM (Advanced Modding) is a third-party Android Mod workbench for *Plants vs. Zombies Heroes*. The **r-2-64 RC1** development catalogs cover the launcher, in-game floating tools, and stock card names in [Simplified Chinese](i18n/r-2-64/zh-CN/), [English](i18n/r-2-64/en-US/), and [Vietnamese](i18n/r-2-64/vi-VN/). The r-2-44 catalogs retain community edits in [English](i18n/r-2-44/en-US/) and reviewed wording and card names in [Vietnamese](i18n/r-2-44/vi-VN/).

[R3-57 RC1 translation guide](i18n/r-3-57/README.md) · [Card text and custom keywords](../Library-docs/24.启动器工作台与手机编辑/09.卡牌文本与自定义蓝字.md) (in Chinese).

The [v6 release history](releases/v6/changelog-en.json) covers public releases through December 6, 2026. See the [R3-57 RC1 development notes](../Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md#r3-57-development) for later test builds.

The [v4 guide](../Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md#v4) (in Chinese) covers the mobile level editor, card class and rarity, stock artwork restoration, and swipe navigation. See the [English changelog](releases/v4/changelog-en.json) for release details.

### R74–R77 development notes

R74 updates bottom navigation, the language picker, and bilingual update notices. R75 recopies the selected game language assets whenever the language is selected again or changed. R76 tests two ARM64 packages. Full includes all 2,880 bundles from official manifest 11066. Standard includes 61 and downloads the rest on first setup. Both passed fresh setup, Vietnamese string and font loading in the original engine, and in-place switching on a Pixel 6. R77 displays **PvZH AM** in Android and adds an **AM** ribbon to the icon. Tapping the icon opened the launcher on the test device. The [development test record](../Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md#r74-r77-development) (in Chinese) lists the tested scope and timings.

For translation feedback, include the locale, file, and JSON key or card GUID. Keep placeholders such as `{0}` and in-game markup intact.

## Góp ý bản dịch tiếng Việt

[Hướng dẫn đóng góp cho R3-57 RC1](i18n/r-3-57/README.md) · [Bản tiếng Việt](i18n/r-3-57/vi-VN/) · [Bản đối chiếu tiếng Trung](i18n/r-3-57/zh-CN/)

[Bộ dữ liệu tiếng Việt của r-2-64 RC1](i18n/r-2-64/vi-VN/) gồm văn bản trình khởi chạy, công cụ nổi trong trò chơi và tên thẻ gốc trong bản dựng phát triển. [Bộ dữ liệu r-2-44 RC1](i18n/r-2-44/vi-VN/) lưu các chỉnh sửa của cộng đồng và tên thẻ đã rà soát theo LawnStrings tiếng Việt. Khi góp ý, vui lòng gửi tên tệp, khóa JSON hoặc GUID của thẻ và cách diễn đạt đề xuất. [Gửi phản hồi trên GitHub](https://github.com/Show-o4210/PvZH-AML/issues/new)
