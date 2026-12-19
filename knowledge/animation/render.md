<!-- knowledge {"id":"animation.render.order","status":"partial","scope":["sprite-renderer","python-preview"],"evidence":["examples/graphics/sprites.py","Library-docs/14.动画资源提取/examples/extract_animation_mov.py","tests/test_graphics.py"],"related":["animation.transform.matrix","animation.clip.curve","assets.sprite.pivot"]} -->
# SpriteRenderer 显隐、层序与固定画布

**先确定该时刻实际可见的图层，再处理先后关系。** 遮挡错误有时来自裁剪轴心，改变层序只会把其他区域的遮挡一起改变。

## 同一时刻的判断

| 检查 | 做法 |
|---|---|
| 归属 | 只取目标根及后代，跨文件用序列化文件和对象编号共同判定。 |
| 姿态 | 先记录 prefab 默认状态，再覆盖该时刻的曲线。未绑定与显式赋空必须分开。 |
| 显隐 | 沿父链核对 GameObject 激活状态，再看 Renderer 启用、最终 Sprite 和颜色 Alpha。不可仅按默认禁用或默认无图提前丢弃节点。 |
| 位置 | 每次切换 Sprite 都按新图自己的矩形、轴心与 PPU 放置。先做局部翻转，再叠加[父子矩阵](matrix.md)。 |
| 绘制 | 当前 Python 预览按 SortingLayerID、SortingOrder、负 Z 排列，先绘制的层会被后续层覆盖。 |

层 ID 数值不一定等于项目实际排序优先级。脚本沿祖先叠加局部 Z 位移和 Z 缩放，未模拟完整的三维投影。这种深度近似、同键遍历次序也不等于相机投影、材质队列、排序组、遮罩和粒子共同决定的结果。若要与原引擎核对，记录同一动作、时刻、姿态、视口和实际图层，不能靠一张缩略图判定。

## 区分三种画面异常

- **某一部件随动作绕错中心**。固定世界参考系，检查[非对称裁剪](../assets/pivot.md)，用另一层稳定点反投影后读取该层 Alpha，界外按透明处理。只有轴心变化时就能消除遮挡的，先不要调深度。
- **整个人物在画框里跳动**。把各采样时刻所有可见图层的四角投到世界，整段共用联合边界、输出密度和边距。逐帧紧裁会抵消真实位移。极大边界先查异常位置、缩放和错误根节点。离场时全透明帧可有意义，整段无可见层则应报错。
- **轮廓出现白边或黑边**。仿射插值前将 RGB 乘 Alpha，插值后只在 Alpha 有效处恢复颜色，再与背景合成。检查透明 PNG 或 RGBA MOV，避免把有色背景的压缩视频当作透明原图。

[共享层收集](../../examples/graphics/sprites.py)与[动态输出](../../Library-docs/14.动画资源提取/examples/extract_animation_mov.py)分别负责姿态材料和视频取样。排错步骤见[动画导出](../../guides/graphics/animation.md)。
