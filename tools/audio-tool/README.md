# Wwise 游戏音频替换工具

> **回包限制**　旧版重建曾丢弃 HIRC。当前工具对含附加块的媒体银行只允许原样透传。改动媒体仅支持已核对的三块布局，默认要求等长。跨银行引用可能另存媒体长度，不能从三块结构推定可以变长。先保留原始输入，再用新目录生成候选。

本项目现位于 [PVZH-Library](../../README.md) 的 `tools/audio-tool/`，独立依赖与运行方式保留。

从主仓库根目录进入本项目后，再执行下方安装和运行命令：

```bash
cd tools/audio-tool
```

**源码与完整包**：Git 源码树包含 Python 脚本与配置；下文所述 BAT、`zSound2wem.cmd`、FFmpeg 和 vgmstream 位于 [原完整 Windows 工具包](https://github.com/Show-o4210/PVZH-audio-tool/releases/tag/%E5%AE%8C%E6%95%B4)。下载后解压到本目录，并保留本仓库较新的 Python 脚本、配置与 README。归档旧仓库后，此下载入口仍保留。

源码命令行入口（解包需自行准备 vgmstream，打包还需 FFmpeg、Wwise 和转换脚本）：

```bash
python -m pip install UnityPy
python pipeline.py extract
python pipeline.py build
```

工具通过 UnityPy 读写 AB 包。下文的「已内置」仅指旧完整工具包。转换工具需另备，确保实际运行的是本目录中的 Python 脚本。

## 先确认支持范围

区块含义、跨银行长度实测和验证步骤见[BNK 区块、媒体引用与安全回包](../../knowledge/audio/repack.md)。

| 场景 | 当前行为 |
|---|---|
| 无改动 | 支持的媒体银行逐字节保留，包括块顺序、对齐间隙和额外块。AB 输入也保留整个原始包。 |
| 等长替换 | 仅支持小端、版本 132、BKHD 载荷 20 字节且依序只有 BKHD、DIDX、DATA 的银行。严格按媒体 ID 覆盖目标区间。 |
| 变长替换 | 仅限已核实无外部长度依赖的独立三块银行。须以 DIDX 顺序从 DATA 偏移 0 开始、16 字节对齐、间隙全零且没有尾隙。符合时才可用 `python pipeline.py build --standalone`，或在手动入口明确确认。 |
| 附加块、外部依赖 | HIRC、STID、STMG、ENVS 和未知块都不解释或重写。同目录有以 Global_Data 开头的文件或同包有多个银行时禁止变长。文件名检查只能提示部分关联，移动文件不解除引用。 |
| 不能确定边界 | 重复块、残余尾字节、非法区块或索引长度、空媒体、重复 ID、区间重叠与越界均报错。无内嵌媒体的控制银行只能通过手动菜单导出及原样导入。 |

回包会重新解析银行，核对媒体 ID、顺序、布局和实际字节。修改 AB 后还会核对目标 TextAsset 和无关对象，暂不回写含非序列化附属文件的 AB。输出经暂存、回读后以硬链接独占创建，需要支持硬链接的文件系统。遇到已有同名结果，先保留并移到其他位置。脚本不验证编码、流式预取、循环点、音乐时长或游戏播放效果。仅在有授权的隔离环境继续验证。

---

## 快速开始

```text
1. 安装依赖：Python 3.10+、UnityPy、Wwise（见下方说明）
2. 将游戏 AB 包放入 input/ab/
3. 双击 1-解包试听.bat
4. 试听 output/extracted/<项目名>/wav/ 中的音频
5. 将替换音频放入 input/replace/<项目名>/，按序号命名（如 001.mp3）
6. 双击 2-打包输出.bat
7. 对 output/modified/<项目名>_modified 做独立解码和播放验证，保留原包
```

---

## 目录结构

```text
项目根目录/
├── 1-解包试听.bat              # 第一步：解包 + 解码试听
├── 2-打包输出.bat              # 第二步：替换 + 转 WEM + 回包
├── pipeline.py                 # 流水线主脚本
├── repack_bnk.py               # 底层 Bank 工具（高级手动入口）
├── zSound2wem.cmd              # 外部音频 → .wem 转换（需 Wwise）
├── config.json                 # 可选音频转换参数
│
├── input/
│   ├── ab/                     # ← 放入游戏 AB 包
│   └── replace/                # ← 放入替换音频（按序号命名）
│
├── output/
│   ├── extracted/              # 解包产物（自动生成，请勿手动修改）
│   └── modified/               # 候选 AB 包
│
├── ffmpeg-8.0.1-essentials_build/   # FFmpeg（已内置，用于格式转换）
│   └── bin/ffmpeg.exe
├── vgmstream-win64/            # WEM 解码工具（已内置）
│   └── vgmstream-cli.exe
└── README.md
```

> 首次打包时，`zSound2wem.cmd` 会在项目根目录自动创建 `wavtowemscript/`（Wwise 转换工程），属于正常运行产物，无需手动处理。

---

## 环境依赖

| 组件 | 是否已内置 | 说明 |
|------|-----------|------|
| Python 3.10+ | 需自行安装 | 运行所有脚本 |
| UnityPy | 需自行安装 | `pip install UnityPy` |
| vgmstream | 已内置 | `vgmstream-win64/` |
| FFmpeg | 已内置 | `ffmpeg-8.0.1-essentials_build/` |
| Wwise | 需自行安装 | [Audiokinetic 官网](https://www.audiokinetic.com/) 下载安装 |

- **解包**：需要 Python + UnityPy + vgmstream（均已就绪或一条 pip 命令）
- **打包**：额外需要本机已安装 Wwise（zSound2wem 调用 WwiseConsole 转换）

---

## 替换音频命名规则

解包后，每条音频会按顺序重编号为 `001`、`002`、`003`……

| 文件 | 说明 |
|------|------|
| `output/extracted/<项目名>/wav/001.wav` | 第 1 条音频，用于试听 |
| `output/extracted/<项目名>/index.txt` | 序号与原始 Wwise ID 的对照表 |
| `output/extracted/<项目名>/manifest.json` | 完整映射数据（脚本内部使用） |

在 `input/replace/` 中按**序号**放置替换文件：

```text
input/replace/<项目名>/001.mp3     ← 替换第 1 条
input/replace/<项目名>/003.wav     ← 替换第 3 条
```

规则：

- **只放要替换的序号**，未提供的条目自动保留原版
- **格式不限**（`.wav` `.mp3` `.ogg` `.flac` 等均可），打包时由内置 FFmpeg 自动转为标准 WAV
- 仅有一个提取工程时，也可直接放在 `input/replace/` 根目录（如 `001.mp3`）。不要同时在根目录和项目目录放置音频
- 序号请对照 `output/extracted/<项目名>/index.txt`，超过 999 项的工程按实际位数命名。重复序号、未知序号和非数字音频名会报错
- 每次 build 都以原始 AB 和本轮替换目录为准。上次用的文件若仍在替换目录内，会再次参与转换。要从替换 A 改为仅替换 B，应先把 A 移出替换目录。提取目录及清单不会被打包步骤改写

`index.txt` 示例：

```text
001  id=72198416  size=5126  duration=1.22s  wav=001.wav
002  id=103099345  size=6680  duration=1.63s  wav=002.wav
```

---

## config.json 配置

```json
{
  "samplerate": "",
  "channels": "",
  "volume": "",
  "conversion": "Vorbis Quality High",
  "ffmpeg": ""
}
```

| 字段 | 说明 |
|------|------|
| `samplerate` | 目标采样率（Hz），留空保持源文件 |
| `channels` | 目标声道（`1`=单声道，`2`=立体声），留空保持源文件 |
| `volume` | 音量，支持倍率（`1.5`）或分贝（`3dB`） |
| `conversion` | Wwise 编码质量，默认 `Vorbis Quality High` |
| `ffmpeg` | FFmpeg 路径，留空则自动搜索项目内 `ffmpeg*/bin/ffmpeg.exe` |

---

## 工作流程

### 阶段一：解包（1-解包试听.bat）

```text
input/ab/ 中的 AB 包
  → UnityPy 读取内部 Wwise Bank
  → 提取 WEM，重命名为 001.wem, 002.wem ...
  → vgmstream 解码为 001.wav, 002.wav ...
  → 生成 manifest.json + index.txt
  → 输出到 output/extracted/<项目名>/
```

### 阶段二：打包（2-打包输出.bat）

```text
input/replace/<项目名>/001.mp3
  → 内置 FFmpeg 规范化为标准 WAV
  → zSound2wem.cmd + Wwise 转换为 001.wem
  → 核对本次转换结果集合、原始银行摘要、DIDX 及允许的变更
  → UnityPy 写回 AB 并回读比对
  → 输出到 output/modified/<项目名>_modified
```

---

## 高级手动入口

如需逐步手动操作，可运行：

```bash
python repack_bnk.py
```

1. 用菜单 1 或 2 在独立空目录解包。保留生成的 `mapping.json`，手动模式使用媒体 ID 文件名。扩展名 `.wem` 只是工具命名，部分媒体可能是 MIDI 或未知格式。
2. 另复制该目录，在副本的 `wem/` 中按 ID 准备本次完整替换集合。菜单 3 读取其中全部 WEM，缺文件的 ID 从原始银行取回。无映射不接受散落 WEM。旧映射缺少原始银行摘要时，保留旧工程并在新目录重新提取。
3. 菜单 4 和 5 可导出和导入 `.bytes`。仅接受与原始银行完全一致或可由受支持的媒体替换生成的内容。手动选择对应的原始 AB，不自动切换到映射里的路径。

从仓库根运行 `python -B -m unittest discover -s tests -p test_audio_integrity.py -v` 可复核合成数据及输入保护。UnityFS 用例需要 UnityPy，流水线用例模拟外部转换。参见[回归测试](../../tests/test_audio_integrity.py)。

---

## 常见问题

### Q: 重包后的 AB 包体积变大了？

UnityPy 重存 AB 时压缩策略可能与原版不同，体积变大属正常现象。只要游戏能正常加载即可使用。

### Q: 可以把 WAV 直接放进 wem 目录吗？

不可以。请将替换音频放入 `input/replace/`，流水线会自动完成 FFmpeg → Wwise → WEM 的全流程转换。

### Q: 打包提示找不到 Wwise？

请先安装 Wwise，并确认安装后系统存在 `WWISEROOT` 环境变量。zSound2wem 依赖 WwiseConsole 进行编码，此步骤无法跳过。

### Q: 打包提示找不到 FFmpeg？

本项目已内置 `ffmpeg-8.0.1-essentials_build/`。若移动了目录结构，可在 `config.json` 中手动填写 `ffmpeg` 的完整路径。

### Q: 一个 AB 包里有多个 Bank？

流水线为每个支持的媒体银行按 `<AB 文件主名>/<银行名>` 分目录提取。替换目录需要保持相同层级。每个输出只修改一只银行，多个输出不会合并。遇到同名工程或不含 DIDX、DATA 的银行会停止，手动菜单可以明确选择单个目标。

### Q: 解包后的 extracted 目录可以删除吗？

流水线提取拒绝同名工程。需要重提时，先保留旧目录及自作媒体并移到项目外，再用新生成的 `index.txt` 核对替换序号。

---

## 打包分发本工具时

以下内容**无需**发给最终用户（使用过程中会自动生成，或属于个人测试残留）：

- `output/extracted/<项目名>/`（解包产物）
- `output/modified/*_modified`（成品 AB 包）
- `wavtowemscript/`（Wwise 转换工程，首次打包自动创建）
- `input/ab/` 中的游戏 AB 包
- `input/replace/` 中的个人替换音频

保留本项目根目录下的脚本、bat、`config.json`、`ffmpeg-*`、`vgmstream-win64/` 及 `input/`、`output/` 中的说明占位文件即可。

---
