# PvZ Heroes Phantom Engine / 幻影引擎

> **先复制工程再编辑。** 旧版模型重建时，650 张卡中有 290 张至少丢失一种根组件。当前实现按编辑意图局部更新，原样保留其余结构。旧工程中已经丢失的字段仍需找原件核对。见[卡牌组件与往返验证](../../knowledge/cards/roundtrip.md)。
>
> **Keep a separate original.** Existing cards are patched in place on a detached copy. Earlier exports may already have lost data. Compare with the original and choose an unused bundle output path.

## 工程保存边界

- 在工程大厅新建时只填未占用的文件名，程序追加 `.phantom`。同名、路径分隔符、Windows 保留名和符号链接会被拒绝。
- 双击当前工程列表里的原卡才能更新该记录。新卡和外部导入的卡须用未占用的正整数 GUID。改号不会自动修复其他卡或牌组中的引用。
- 保存会在同一目录写入临时文件，核对字节和 JSON，再一次性替换已加载的工程。若源文件已改变，保留当前草稿并核对磁盘版本。避免多进程同时写同一文件。请勿将此机制当作历史备份或断电恢复保证。
- 复制现有卡时，从独立的 JSON 表或工程副本导入，再给它分配空闲 GUID。工程中双击卡牌后改号会迁移当前记录。导入与改号都要另行检查技能引用、资源标识和本地化文字。
- 编辑已有场景能力卡保留原结构。切换场景模板请新建卡牌。种族分逻辑 ID 和显示名称，原表以外的映射须另验。清空列表会保留外层组件，按位置删除整个组件仅提供模型 API。
- 费用、攻血与展示值联动。增删关联技能时同步对应标签，原始重复标签、顺序和手动选择独立保留。出现多个候选组件、计数器或单值技能槽冲突时，停止该编辑并核对原始结构。
- 导出按钮与 Ctrl+E 都会先尝试保存当前修改。使用匹配的底包，目标必须是唯一且精确命名为 `cards` 的 TextAsset。按 GUID 合入整张工程卡，输出到未占用的新路径。导出前后对照完整卡表和其他 Unity 对象。原引擎加载、对局效果仍需另验。
- 从仓库根目录运行 `python -B -m unittest discover -s tests -p "test_project*.py"`。测试只用合成工程。另运行 `python -B -m unittest discover -s tests -p "test_card*.py"` 复核整表、离屏界面、临时工程和合成 UnityFS。

本项目现位于 [PVZH-Library](../../README.md) 的 `tools/card-editor/`，独立依赖与运行方式保留。

从主仓库根目录进入本项目后，再执行下方安装和运行命令：

```bash
cd tools/card-editor
```

**Version:** 2.1  

A desktop GUI tool for **Plants vs. Zombies Heroes** card modding: edit card JSON fields, build ability logic trees, manage multi-card projects (`.phantom`), and inject changes into Unity AssetBundles.

中文界面 + English UI（主题设置页一键切换）。

---

## Features

| Area | Description |
|------|-------------|
| **Projects** | Multiple `.phantom` mods, card roster, dirty-save prompts |
| **Basic** | GUID, cost, attack/health, faction, set, flags, UI ability tags, affinities |
| **Subtypes / Tags** | Logic vs display layers, custom subtype library, tag library |
| **Abilities** | Component abilities + granted triggered abilities (e.g. double strike / overshoot) |
| **Logic editor** | Visual tree: triggers → filters → targets → effects; undo/redo; presets |
| **Export** | Inject all project cards into the game `cards` TextAsset / bundle |
| **Theme + Language** | Multiple themes; **中文 / English** shell UI |
| **Help** | In-app guide (matches this README in spirit) |

---

## Requirements

- **Python** 3.10+ (tested on 3.13 / 3.14)
- **Windows** recommended (path defaults and batch launcher)
- Dependencies:

```bash
pip install -r requirements.txt
```

Packages:

- `PySide6` — GUI  
- `UnityPy` — AssetBundle read/write  

---

## Run

```bash
pip install -r requirements.txt
python main.py
```

Or double-click `开始.bat` (Windows).

Use matching input data you are allowed to modify. The existing reference files are subject to [their own terms](../../LICENSES.md).

- `data/card_data_5` — original AB / raw bundle (for export inject)  
- `data/card_data_5.json` — optional JSON pool for import  
- `uuid.txt` — known card GUID → display name (included for offline lookup)  

All paths resolve from the **application directory** (where `main.py` lives), not the process CWD.

---

## Quick workflow

1. **Projects** → create / open a `.phantom` project  
2. New card or import from JSON (Basic tab)  
3. Edit Basic / Subtypes / Tags / Abilities / Logic  
4. **Ctrl+S** — save into project  
5. **Export** — set In/Out paths → build mod bundle  
6. Deploy output with your mod loader  

### Shortcuts

| Key | Action |
|-----|--------|
| Ctrl+S | Save card to project |
| Ctrl+E | Export pack |
| Ctrl+Z / Ctrl+Y / Ctrl+Shift+Z | Logic undo / redo (focus in Logic tab) |
| Ctrl+C / Ctrl+V | Logic node copy / paste |
| Delete | Delete logic nodes |

---

## Language (i18n)

- Switch on **Theme** tab: **中文** / **English**  
- Preference stored in `QSettings` (`language`)  
- Implementation: `i18n.py` + each tab’s `retranslate_ui()`  
- Skill **node library**, param/enum labels, palette subcategories, and NL ability text: `localization.py` + `logic_translator.py` (follow current language)  
- Palette search matches both display labels and engine class names (`DamageEffect`, etc.)

---

## Project layout

```text
.
  main.py              # entry
  ui_main.py           # main window
  i18n.py              # UI zh/en strings
  card_model.py        # card ↔ engine JSON
  project_manager.py   # .phantom projects
  bundle_packer.py     # UnityPy inject
  logic_library.py     # ability node definitions
  logic_translator.py  # NL description of abilities
  localization.py      # node/param/enum display names (zh+en)
  config.py            # rarities, subtypes, paths
  ui/                  # tabs + logic editor
  data/                # local game dumps only (gitignored)
  projects/            # user projects (gitignored)
  out/                 # export output (gitignored)
  requirements.txt
  README.md
  LICENSE
```

---

## Known limitations

- Ability **natural-language** descriptions cover common components; exotic nodes may show simplified text  
- Unknown engine components retain their raw structure. Edits with ambiguous targets are rejected
- Export saves pending edits and merges whole project cards by GUID into one exact `cards` TextAsset in a new file

---

## License / credit

Personal / community modding tool for PvZ Heroes.  
Game assets and trademarks belong to their respective owners.  
Use only with data you are allowed to modify.

---

## Changelog (recent)

- **v2.1** — Bugfix batch (GUID ghost, subtypes crash, undo/redo, paths, translator Descriptor); UI i18n zh/en; Help tab; README  
- **v2.1+** — Full skill-node EN localization (palette, inspector, NL descriptions); language switch refreshes node labels

---

Happy modding / 祝改卡顺利！
