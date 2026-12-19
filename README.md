# PvZ Heroes Advanced Modding Library

English | [简体中文](README_zh_CN.md) | [Tiếng Việt](README_vi_VN.md)

A community reference for **Plants vs. Zombies Heroes** mod developers. [Start with the Chinese tutorial](Library-docs/前言.md) or find a specific task in the [Library 2.0 map](MAP.md). Most technical pages are in Chinese.

**[What's new in 2.0](CHANGELOG.md)** · [Card editing and round trips](knowledge/cards/roundtrip.md) · [SoundBank repacking](knowledge/audio/repack.md) · [Tool safety](guides/tool-safety.md) · [Protecting saves](guides/save-safety.md)

Each [topic](reference/topics.json) has a stable ID, scope and evidence. Check the limits before applying a result to another version. The desktop tests cover data integrity. Gameplay and audio playback need separate checks. See [maintenance and testing](agents/knowledge.md) to contribute.

- **Graphics** · [Sprites](guides/graphics/sprites.md), [animation](guides/graphics/animation.md), [collection artwork](knowledge/assets/references.md#collection)
- **Game and launcher** · [Card text and tooltips](knowledge/cards/text.md), [localization checks](knowledge/localization/display.md), [offline startup](knowledge/saves/offline.md)

Join the [Telegram chat](https://t.me/PvZH_AM) for discussion.

The [launcher project](pvzh-launcher/README.md) includes versioned catalogs for Simplified Chinese, English, and Vietnamese, with reviewed Vietnamese wording and card names. The [capability guide](Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md) records test coverage by version and separates device tests from original-engine results. This repository contains documentation, public tools, and curated evidence. References marked as workspace paths identify records in the full development workspace.

[PvZH AM v6 release history](pvzh-launcher/releases/v6/changelog-en.json) · [R3-57 RC1 development notes](Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md#r3-57-development) · [Offline play and local accounts](Library-docs/27.离线游玩与本地账号/游玩指南.md)

[Card text and custom keywords (Chinese)](Library-docs/24.启动器工作台与手机编辑/09.卡牌文本与自定义蓝字.md) · [Help translate the launcher](pvzh-launcher/i18n/r-3-57/README.md)

## Start here

| If you want to... | Start with... |
| --- | --- |
| Find any document, including older references, tool internals, and test records | [Document index](文档总索引.md) · [Machine-readable catalog](DOCUMENT-CATALOG.json) |
| Check stable and development capabilities and test coverage | [Capabilities by version](Library-docs/24.启动器工作台与手机编辑/05.当前版本能力.md) |
| Troubleshoot launch failures, crashes, errors, or features that do not work | [Troubleshooting and pitfalls](Library-docs/24.启动器工作台与手机编辑/06.故障排查与避坑.md) |
| Learn about mobile card authoring, artwork, AI, and asset handling | [Chapter 24](Library-docs/24.启动器工作台与手机编辑/README.md) |
| Learn about PvZH AM or help translate its interface | [PvZH AM](pvzh-launcher/README.md) |
| Create your first mod | [Introduction](Library-docs/前言.md) → [Toolchain](Library-docs/01.工具链介绍/README.md) → [Standalone basic walkthrough](Library-docs/08-basic-mod-walkthrough.md) |
| Use an AI agent to carry out tasks | [Agent entry rules](AGENTS.md) → [Task routing](MAP.md) |
| Look up original card, level, or localization data | [Card data](Library-docs/02.卡牌数据说明/README.md) · [Level index](Library-docs/09.关卡修改/INDEX.md) · [Localization](Library-docs/03.本地化说明/README.md) |
| Check licenses, authorship, and migration sources | [License index](LICENSES.md) · [Terms of use](许可与使用条款.md) · [Migration record](MIGRATION.md) |

The Android product, public Python tools, and capabilities of the original game are three separate scopes. A component that can be edited manually is not necessarily exposed through an AI tool. Likewise, a feature unsupported by a particular tool is not proof that the original game engine cannot do it. Static/local tests, real Android UI tests, original-engine tests, live-match tests, and tests with real models are documented separately.

## Tools and mods

| Project | Entry point | Scope |
| --- | --- | --- |
| Card Editor / Phantom Engine | [tools/card-editor](tools/card-editor/README.md) | Desktop Python tools for card JSON, skill trees, and Bundles; this is not the mobile editor |
| PVZH-UABE | [tools/pvzh-uabe](tools/pvzh-uabe/README.md) | Historical Android editor for exporting, previewing, and replacing card JSON in a Unity Bundle |
| Level Editor | [tools/level-editor](tools/level-editor/README.md) | Python tools for level configuration, events, and Bundles |
| Audio Tool | [tools/audio-tool](tools/audio-tool/README.md) | Audio extraction, conversion, and replacement; prepare external tools as described in its documentation |
| Paper-doll asset tool | [tools/auto-paper-doll](tools/auto-paper-doll/README.md) | Experimental prototype for reskinning Unity character assets; full reference validation has not yet passed |
| Local Inventory Mod | [mods/local-inventory](mods/local-inventory/README.md) | Standalone static patch and local card-library contract; not the PvZH AM runtime |
| Natural-language original-card authoring core | [tools/natural-card-author](tools/natural-card-author/README.md) | Constrained plan → original-game components / Chinese text / Bundle workflow; see its own v1 contract |

Each tool has its own dependencies, inputs, outputs, and license. Open the relevant subdirectory and read its README before installing anything. Original game data must be supplied by the user.

## Documentation map

The [Library-docs tutorial index](Library-docs/README.md) collects the numbered chapters, the standalone walkthrough, and historical tutorials.

| Chapter | Topics |
| --- | --- |
| [00. Game introduction](Library-docs/00.游戏介绍/README.md) | Engine versions, asset directories, and beginner pitfalls |
| [01. Toolchain](Library-docs/01.工具链介绍/README.md) | AssetStudio, UABEA, Unity, mobile workflows, and community tools |
| [02. Card data](Library-docs/02.卡牌数据说明/README.md) | Card JSON, component structures, skill logic trees, and historical examples to verify against your input |
| [03. Localization](Library-docs/03.本地化说明/README.md) | Localization files, shared markers, batch translation and name synchronization, practical Chinese-language packs, and validation boundaries |
| [04. Basic texture editing](guides/graphics/textures.md) | Finding, exporting, and replacing textures; dimensions and formats |
| [05. Intermediate texture editing](knowledge/assets/references.md) | A/B bundles, pointer redirection, node insertion, and troubleshooting |
| [06. Animation editing](knowledge/animation/clip.md) | Unity 2D animation, motion redirection, and practical analysis |
| [07. Audio editing](Library-docs/07.音频修改/README.md) | Locating audio, replacing WEM/SoundBank files, extracting and arranging BGM, and dynamic verification |
| [08. Adding a video component](Library-docs/08.加入新组件-视频/README.md) | VideoPlayer injection, PPtr rebinding, and mesh handling |
| [09. Level editing](Library-docs/09.关卡修改/README.md) | Level JSON, story events, and visual editing |
| [10. Decks and AI deck-building](Library-docs/10.卡组与AI构筑修改/README.md) | Deck structures, AI deck-building, and local debugging |
| [11. Advanced static techniques](Library-docs/11.静态高级实战/README.md) | Static patching of `libil2cpp.so` and merging local card libraries |
| [12. Advanced static techniques II](Library-docs/12.静态高级实战2/README.md) | Extending Mod Base capabilities, Grant armor, and dual-track UI |
| [13. Combining texture assets](guides/graphics/sprites.md) | Reconstructing Unity 2D parts, assembling idle first frames, and batch Python scripts |
| [14. Extracting animation assets](guides/graphics/animation.md) | Offline AnimationClip reconstruction, fixed-canvas rendering, MP4/MOV, and batch extraction |
| [15. Exploring dynamic runtime behavior](Library-docs/15.动态运行时初探/README.md) | Frida instrumentation, IL2CPP symbol mapping, and dual-track Hook basics |
| [16. Rootless mobile deployment](Library-docs/16.免Root移动端落地/README.md) | Embedding Frida Gadget, Smali startup interception, and long-term signing practices |
| [17. Dynamic interaction with the Unity engine](Library-docs/17.Unity引擎动态交互/README.md) | Unity thread safety and practical UnitySynchronizationContext scheduling |
| [18. Hybrid development with modern native floating UI](Library-docs/18.现代原生浮窗UI混合开发/README.md) | Native floating-window architecture, avoiding render-loop deadlocks, and scrollbar pitfalls on newer Android versions |
| [19. Benign modding: offline deck sharing](Library-docs/19.良性Mod实战-离线卡组分享/README.md) | PVZH1 protocol design, card compliance validation, and native persistence |
| [20. Improving the engineering experience: asset gatekeeping and tutorial skipping](Library-docs/20.工程体验跃迁-资源门卫与教程跳过/README.md) | Pre-Unity asset gatekeeping, full asset/FTUE handling, original/mod2 switching, and delivery validation |
| [21. Semantic debugging and practical skill extensions](Library-docs/21.语义调试与技能扩展实战/README.md) | Coordinate-free testing, cache and Gadget contracts, effect ownership, history/animation, R19 validation, combined actions, global experimental capabilities, and cold-start permissions |
| [22. Natural-language original-card authoring](Library-docs/22.自然语言原版制卡/README.md) | Original-game knowledge index, AI planning contract, deterministic compilation, DeepSeek evaluation, and future UI/Hook boundaries |
| [23. Card identity and asset mapping](Library-docs/23.卡牌身份与资源映射/README.md) | GUID / prefabName / Chinese keys, manifests and Bundle assets, reuse of original assets for historical R9 cards, cumulative editing, and real-device evidence |
| [24. PvZH AM workbench and mobile editing](Library-docs/24.启动器工作台与手机编辑/README.md) | Capabilities by version, mobile authoring, artwork, and troubleshooting |
| [Assets](资源/) | Example files, indexes, older notes, and practical materials |
| [Agent guide](MAP.md) | Basic authoring, runtime skill workflows, semantic testing, evidence boundaries, device fallback, and standalone walkthrough |

## Usage notes

This repository is intended for technical research, learning, discussion, and documentation. It is not affiliated with EA, PopCap, or the official *Plants vs. Zombies Heroes* project. Game names, characters, and related assets remain the property of their respective rights holders. Do not use this material to disrupt game services, harm other players' experiences, or engage in other prohibited activities.

If a documented procedure does not match your environment, first verify that your game version, Unity version, tool version, and target files are compatible. Contributions that add useful information or correct documentation are welcome through Issues and Pull Requests.

## License

The **original documentation and editorial organization** in the library portion of this repository are licensed under the [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License (CC BY-NC-SA 4.0)](https://creativecommons.org/licenses/by-nc-sa/4.0/).

| File | Description |
| --- | --- |
| [LICENSES.md](LICENSES.md) | License boundaries; four imported projects retain their MIT licenses and original author notices |
| [LICENSE](LICENSE) | Formal license declaration (CC BY-NC-SA 4.0) |
| [Chinese terms of use](许可与使用条款.md) | Detailed terms in Chinese, including attribution, non-commercial boundaries, and restrictions on repackaging and misattributed donations |

**You may:** use the material for personal learning, redistribute it non-commercially, and adapt and republish it under the same license with proper attribution.  
**You must:** retain attribution to the author (休切尔 / Show-o4210), the work title “PVZH Library,” the official repository link, and the license notice.  
**You may not:** remove attribution and repackage the entire work, impersonate the original author, sell this documentation as a paid product, or remove its source and redirect donations to yourself.

The original content in `tools/card-editor/`, `tools/level-editor/`, `tools/audio-tool/`, and `mods/local-inventory/` is separately licensed under the MIT license in each directory. The non-commercial and ShareAlike conditions above apply only to content covered by the library's CC license.

The original PVZH-UABE archive is licensed under [GPL-3.0-or-later](tools/pvzh-uabe/COPYING). See the [license index](LICENSES.md) for its scope.

Official game assets, exported game data, and third-party tools are **not** covered by this license. For the complete terms, see [许可与使用条款.md](许可与使用条款.md).

```text
Author: 休切尔 (Show-o4210)
License: CC BY-NC-SA 4.0
Official repository: https://github.com/Show-o4210/PvZH-AML
Homepage: https://github.com/Show-o4210
```

## Support the author

Organizing, verifying, and writing this material takes a considerable amount of time. If this little library has helped you, you are welcome to buy the author a drink. Donations are entirely voluntary. Thank you for your support!

<p align="center">
  <img src="support.png" alt="Author donation QR code" width="360">
</p>

> The donation channel shown above belongs to the original author only. Third-party mirrors that display payment information must clearly identify the original author and link to the official repository. They must not impersonate the author. See [许可与使用条款.md](许可与使用条款.md).

---

May every pitfall you encounter become a stepping stone for those who come after you.
