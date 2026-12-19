# 知识登记与增量检查

Library 2.0 维护合同自 2026-12-20 生效。通用事实只在一个主题维护，操作步骤进 guides，字段表与机器索引进 reference，可运行实现进 examples，回归进 tests。工具和 Mod 案例在各自项目内维护。待证假设进 research，退役记录按需进 archive。现存 Library-docs 保留原有地址、标题和适用版本。

## 新增或更正

正式页放在 knowledge 下。先写一个机器可读的 JSON 注释，再写唯一一级标题、核心判断、范围、失败例和复核方法。以下为格式示意。

```md
<!-- knowledge {"id":"assets.sprite.pivot","status":"partial","scope":["裁图"],"evidence":["tests/test_graphics.py"],"related":["assets.sprite.rect"]} -->
# 轴心与裁剪
```

- ID 由至少两段小写英文组成，段内可含数字或短横线，点号分隔。按领域和概念命名，禁用章节号、临时版本和重复 ID。移动时保留 ID，确需改名在 [映射表](../reference/legacy.json) 的 aliases 指向现有 ID。章节映射以实际旧目录名为键，旧正文需标明历史并链接当前权威页。旧 GitHub 路径、标题和脚本参数保留，原始历史证据不因更正而重写。
- scope 为非空范围列表。related 仅列必要主题，可省略。evidence 使用库根相对路径，可加 Markdown 锚点。verified、partial 和 incorrect 必须有可定位证据。命题状态不同就在正文逐项标明，页级状态取适用范围的保守判断。程序只检查引用，维护者检查证据能否支持结论。
- verified 限声明范围通过，partial 仅特定条件成立，experimental 为实验，historical 仅适用旧环境，deprecated 已明确退出，incorrect 有直接反例，unverified 证据不足。错误页保留反例和替代入口，禁止作为当前做法推荐。
- 合成测试说明输入、预期、误差和拒绝条件。真实样本只写可公开的匿名结果。按[许可索引](../LICENSES.md)核对原创、第三方和译稿来源。中文为技术主稿，多语入口跟随新增主题，保留人工翻译，未翻译时指明语言。

## AM 触发条件

发现旧结论错误、原版新机制、可复用处理方法、工具与引擎差异、实测反例或公开支持变化时，按主题登记对象、版本、旧结论、证据、影响入口和公开边界。已确认可公开的改权威页与必要用例，再查直接调用方。未经确认的留研究或待同步记录，私有内容只留在所属工程。普通样式、文案、无关构建和业务维护不触发全库审计。用户步骤改变只更新对应入口。

## 命令

在库根执行，Python 3.10+，维护脚本仅用标准库。

```sh
python -B tools/library_index.py --changed knowledge/assets/pivot.md tests/test_graphics.py
python -B tools/library_index.py --write
python -B tools/library_index.py --check
python -B -m unittest discover -s tests
```

增量检查依赖上次生成的主题索引，传入现存文件的相对路径。读取受影响主题、证据及直接相关文档。重命名、删除、调整入口映射或生成器、批量迁移及交付前做全量检查。生成命令更新索引，检查命令只比较，运行图形与工具测试另看相应依赖。链接检查限本库相对目标和近似 GitHub 锚点，不验证外部服务、动态路径或真实设备效果。

MAP 只维护面向任务的短路由。完整主题关系、反向引用与章节去向由工具生成。兼容目录保留历史产品快照，版本提及不代表支持。新增主题无需手工维护多份文件清单。

仅检查索引和排障保护可运行 `python -B -m unittest discover -s tests -p "test_library_index.py"`。全套测试复用[编辑器依赖](../tools/card-editor/README.md)与[图形环境](../guides/graphics/sprites.md)，包括 PySide6、UnityPy、NumPy、OpenCV 和 Pillow。查看跳过项，缺依赖时不能宣称已验证 Qt 交互或 UnityFS 往返。合成测试无需原始游戏包或设备。
