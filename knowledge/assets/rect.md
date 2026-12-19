<!-- knowledge {"id":"assets.sprite.rect","status":"partial","scope":["unity-sprite","UnityPy 1.25.0"],"evidence":["examples/graphics/geometry.py","examples/graphics/sprites.py"],"related":["assets.bundle.references","assets.sprite.pivot","assets.sprite.atlas"]} -->
# 判定 Sprite 的原始矩形和解码画布

**先问像素从哪里来，再算轴心。** 一张 Texture2D 可以供多个 Sprite 共享。同一个 Sprite 从原图矩形取像素、从渲染数据解码、从网格重新光栅化，返回的画布可能各不相同。宽高碰巧一样也不能证明原点和方向相同。

| 读到的量 | 坐标与单位 | 诊断用途 |
|---|---|---|
| `m_Rect` | 原始矩形，像素 | 宽高是归一化轴心的基准。x、y 用于定位原图区域。 |
| `m_Pivot` | 相对于原矩形左下的归一化位置 | 还原局部像素轴心。不能假定居中。 |
| `m_RD.textureRect` | 渲染数据在来源纹理中的矩形，像素 | 未打包时可与解码边界对照。使用 Atlas 替代记录时须改查实际来源。 |
| `textureRectOffset` | 常规同向裁图相对原矩形左下的偏移，像素 | 描述左、下被裁掉多少。与纹理矩形在大图中的 x、y 用途不同。 |
| `m_PixelsToUnits` | 每个局部单位的像素数，简称 PPU | 决定世界尺寸。20 px 在 100 PPU 下占 0.2 个局部单位。 |
| 实际解码图 | 本例图像原点在左上，像素边界坐标 | 量取真实宽高，记录解码器是否已裁切、反转、还原方向或补边。 |

## 从一块图走到正确的分支

1. [核对引用](references.md)，记录具体的 Sprite、纹理、依赖和解码器。整张共享纹理不能直接代替单个 Sprite。
2. 能证明画布正好是完整原始矩形时用[全幅分支](pivot.md#full)。同向且像素比例不变、只保留裁后矩形时用[裁图分支](pivot.md#trimmed)。
3. 发现打包位、Atlas 替代、缩放或非矩形重绘时先读[图集与网格限制](atlas.md)。无法确定坐标系就停止该层的可靠输出判定。
4. 核对解码尺寸时按当前解码器分别处理矩形两端。带小数的左边和右边各自取整，跨度有时与先算宽度再取整相差 1 px。不要用整除、四舍五入轴心或扫描首个非透明像素去抵消差异。

[公开几何实现](../../examples/graphics/geometry.py) 对支持的图像做条件检查；[组装代码](../../examples/graphics/sprites.py) 负责角色层级。这里描述已检查的 UnityPy 输入，未建立所有 Unity 版本和其他导出器间的等价性。
