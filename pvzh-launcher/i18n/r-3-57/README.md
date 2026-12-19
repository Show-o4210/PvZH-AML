# R3-57 RC1 界面翻译贡献指南

2026-12-13 · v6.1 准备期间的贡献词表。中文是对照稿。英文、越南语中值为 `""` 的项目等待翻译。可只提交一条。旧版请看[历次词表](../../README.md#启动器本地化)。

**English** · Start with [card text](en-US/proposed/card-text.json) beside the [Chinese reference](zh-CN/proposed/card-text.json). Fill empty values in the target locale. Keep keys, placeholders, tags, and line breaks unchanged. The files under `proposed/` are for review and are not loaded by the app.

**Tiếng Việt** · Mở [văn bản thẻ](vi-VN/proposed/card-text.json) và [bản đối chiếu tiếng Trung](zh-CN/proposed/card-text.json). Điền các giá trị còn trống. Giữ nguyên khóa, biến, thẻ định dạng và ký hiệu xuống dòng. Các khóa trong `proposed/` đang chờ xét duyệt, ứng dụng chưa sử dụng chúng.

## 从哪里开始

下表每行是同一组键，三个文件的顺序一致。每种目标语言有 937 个空值，其中 114 个已有程序键，823 个是为直接写在界面上的中文拟定的贡献键。

| 范围 | 每种语言待译 | 中文对照 | English | Tiếng Việt |
| --- | ---: | --- | --- | --- |
| 启动器新增键，含 268 条已有译文 | 109 | [中](zh-CN/launcher/added-since-r-2-64.json) | [EN](en-US/launcher/added-since-r-2-64.json) | [VI](vi-VN/launcher/added-since-r-2-64.json) |
| 改过原文的外观提示，搜索 `editor.artwork.` | 5 | [中](zh-CN/launcher/editor.json) | [EN](en-US/launcher/editor.json) | [VI](vi-VN/launcher/editor.json) |
| 候选 · 卡牌文本、蓝字和模板 | 114 | [中](zh-CN/proposed/card-text.json) | [EN](en-US/proposed/card-text.json) | [VI](vi-VN/proposed/card-text.json) |
| 候选 · 卡牌筛选、工作台与长图 | 140 | [中](zh-CN/proposed/card-library.json) | [EN](en-US/proposed/card-library.json) | [VI](vi-VN/proposed/card-library.json) |
| 候选 · 游玩、存档、首次准备 | 143 | [中](zh-CN/proposed/play.json) | [EN](en-US/proposed/play.json) | [VI](vi-VN/proposed/play.json) |
| 候选 · 教程与帮助 | 39 | [中](zh-CN/proposed/guides.json) | [EN](en-US/proposed/guides.json) | [VI](vi-VN/proposed/guides.json) |
| 候选 · Mod 集与云端下载 | 113 | [中](zh-CN/proposed/mods.json) | [EN](en-US/proposed/mods.json) | [VI](vi-VN/proposed/mods.json) |
| 候选 · 纸片人、贴图和部件 | 95 | [中](zh-CN/proposed/artwork.json) | [EN](en-US/proposed/artwork.json) | [VI](vi-VN/proposed/artwork.json) |
| 候选 · 模板动作、时间轴与曲线 | 179 | [中](zh-CN/proposed/timeline.json) | [EN](en-US/proposed/timeline.json) | [VI](vi-VN/proposed/timeline.json) |

## 提交一条翻译

1. 在表中打开中、英或中、越两个文件，用相同的键找原文。例如 `editor.text.template.summon` 的中文为 `由{0}召唤`，这里的 `{0}` 会替换成卡名。
2. 只改目标语言的值。举例，英语可以写成 `"editor.text.template.summon": "Summoned by {0}"`。保留占位符的编号和次数。词序可以按目标语言调整。
3. 保持 UTF-8 JSON 有效。保留标记 `[teamup]`、`[+1a]`、`[+1h]`，以及原有的大小写、前后空格和换行。JSON 源文件中的 `\n` 表示实际换行，`\\n` 解码后是游戏文案使用的反斜杠和 n。牌组分享头 `PVZH1` 须保持大写。
4. 提交 Pull Request，或在 [Issue](https://github.com/Show-o4210/PvZH-AML/issues/new) 中附上语言、相对路径、键、建议译文和出现位置。可用[手机操作示例](../../../Library-docs/24.启动器工作台与手机编辑/09.卡牌文本与自定义蓝字.md)核对语境。

## 词表范围

- `launcher/` 每种语言 6,496 个程序键。沿用 [r-2-64](../r-2-64/) 的文件划分，保留全部 6,119 个旧键，新增 377 个。按 RC1 有效字典和 APK 字符串核对，中文占位留空以便补译。旧译仍可在历史目录查阅。
- `proposed/` 每种语言 823 个候选键。按使用场景整理界面中文，把运行时拼接的卡名、数量等位置写成 `{0}`、`{1}`。这些键尚未接入程序，范围限上表列出的界面，未收录内部诊断、测试指令和模型提示。
- `floating-tools/` 每种语言 412 个工具键，另有 5 个与启动器共用的社区入口键。修改共用文案时，请同步修改 `launcher/` 中的同名键。越南语牌组导入提示沿用程序要求的 `PVZH1`。参见[社区校对记录](../../translation-fixes/CONTRIBUTORS.md)。
- `card-names.json` 按 GUID 对照 579 个原版卡名。自制卡的名称和解释随作品保存。

本目录用于收集翻译建议。提交译文后仍需审核和接入。请勿把带空值的贡献文件直接作为应用语言包或游戏中文资源使用。
