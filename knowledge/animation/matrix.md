<!-- knowledge {"id":"animation.transform.matrix","status":"partial","scope":["2d-affine","column-vectors"],"evidence":["examples/graphics/sprites.py","tests/test_graphics.py"],"related":["assets.sprite.pivot","animation.clip.curve","animation.render.order"]} -->
# 父子节点矩阵与局部坐标

**列向量约定下，子节点世界矩阵等于父节点世界矩阵乘子节点局部矩阵。** 从当前时刻的姿态取值，未绑定的分量沿用 prefab 默认值。沿父链累乘，不能只相加位置，父级旋转和缩放也会作用于子级的位移。

## 局部到世界

用齐次列向量 (x,y,1)。局部点先按 (sx,sy) 缩放，绕局部原点旋转 θ，再平移 (tx,ty)。以下角度在 Y 向上的平面中定义，c = cos θ，s = sin θ。

```text
L = T R S = [ c·sx   −s·sy   tx ]
            [ s·sx    c·sy   ty ]
            [  0        0     1 ]
Wroot = Lroot
Wchild = Wparent Lchild
```

例如父节点先将 X 缩放到 2 倍，再逆时针旋转 90°，最后平移到 (10,20)。子节点只在自身父坐标里平移 (3,1)。它的原点变为 (6,1) → (−1,6) → **(9,26)**。若父级 X 改为 −2，结果是 **(9,14)**。当非均匀缩放遇到不同方向的旋转时，保留矩阵连乘，强行拆回一个角度和两条轴长可能丢失剪切。

## 图像、节点和画布

1. [还原图像轴心](../assets/pivot.md)，由图像顶部向下的像素得到以轴心为原点、Y 向上的局部单位。
2. 该 Renderer 的 FlipX、FlipY 只镜像自己的局部图像。Transform 的负缩放进入 L，会传给子节点。两者同时出现时分别作用，不能统一改父节点的符号。
3. 用 W 将局部点送到世界空间。渲染时用统一的输出密度 d、世界左边界 xmin、上边界 ymax 和边距 b 转到画布，得到 ((X−xmin)d+b, (ymax−Y)d+b)。这里 d 和源图层的 PPU 各自独立。

从某一图层取测试点，映射至世界后再用另一层完整像素到世界变换的逆矩阵，可以在同一时刻检查遮挡。逆变换仅适用于非奇异矩阵。尺度为零时不能用逆矩阵判断遮挡。

[local_matrix 与 world_matrix](../../examples/graphics/sprites.py) 只处理平面变换。绕 Z 轴的四元数可用 2·atan2(z,w) 得角度，不能直接还原具有明显 X/Y 倾角的三维旋转。世界深度另见[排序边界](render.md)。用[合成回归](../../tests/test_graphics.py)核对正常、镜像和旋转路径。
