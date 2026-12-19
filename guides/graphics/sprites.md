# 从一个角色导出静态拼图

从仓库根目录运行，保留整个目录结构。第 13、14 章旧路径会加载 [examples/graphics](../../examples/graphics/sprites.py) 的共享实现。不要只复制旧脚本或复用旧成图。以下命令用 PowerShell，示例目录名、文件名与根 UUID 都需换成自己的值。

## 先做无素材回归

在独立 Python 环境中使用 UnityPy 1.25.0、Pillow、NumPy 和 opencv-python。已有兼容环境可跳过安装。先核对[回归内容](../../tests/test_graphics.py)。

```powershell
python -m pip install UnityPy==1.25.0 Pillow numpy opencv-python
python -B -m unittest discover -s tests -p 'test_graphics*.py'
```

## 准备一套自己的输入

使用可信的平铺目录 `input/autotagged/`，把主包和依赖放在同一层。准备 UTF-8 的 `input/cab_index.json`。从每个序列化文件读取实际 CAB 名，取小写文件名作键、对应的磁盘包名作值。若同一键对应不同文件，先分离版本。不要把下例值当真实资源。

```json
{"cabs":{"cab-abc":"sample_1","cab-def":"parts_2"}}
```

单张图按[身份与依赖](../../knowledge/assets/references.md)取得角色根 UUID。批处理另需 `input/cards.json`，每行的 TEXTURE_NAME 须指向本次平铺目录中的真实文件，不能假定等于 BUNDLE 的最后一段。只用可信的文件名和互不冲突的编号、分类与名称。

```json
[{"GUID":"1","UUID":"sample-root","NAME_CN":"样例","NAME_EN":"Example","FACTION":"示例阵营","TYPE":"单位","TEXTURE_NAME":"sample_1"}]
```

## 先比默认姿态和待机首帧

每次使用新的输出目录。单图脚本不加 `--idle` 时使用 prefab 默认状态。两图不同可能来自姿态、换帧或显隐，不必立即调整轴心。

```powershell
$single = 'Library-docs/13.贴图资源拼接/examples/rebuild_sprite.py'
$source = @('input/autotagged/sample_1','--uuid','sample-root','--bundles','input/autotagged','--cab-index','input/cab_index.json')
python -B $single @source --output out-check/default.png
python -B $single @source --idle --output out-check/idle.png
python -B Library-docs/13.贴图资源拼接/examples/batch_rebuild_sprites.py --index input/cards.json --bundles input/autotagged --cab-index input/cab_index.json --limit 1 --workers 1 --output out-batch
```

读取批处理的 `处理报告.json` 和标准错误。先确认目标条目确实进入报告，再看状态、动作名、图层数、依赖数和输出位置。missing_bundle 查磁盘文件名，missing_root 查根，missing_idle 查动作，no_layers 查可见性和依赖。缺失 Sprite 依赖可能警告并跳过该层，成功写出 PNG 仍可能缺部件。遇到 UnsupportedGeometry，按[图集和网格边界](../../knowledge/assets/atlas.md)核查，不要改回旧算法。

最后抽查一个偏心裁图和一个无裁图，按[轴心公式](../../knowledge/assets/pivot.md)确认局部原点，再用[父子矩阵](../../knowledge/animation/matrix.md)核对角点。需要看整段动作时继续[动画导出](animation.md)。
