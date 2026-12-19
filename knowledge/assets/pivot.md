<!-- knowledge {"id":"assets.sprite.pivot","status":"partial","scope":["unity-sprite","unrotated-1x","top-left-image"],"evidence":["examples/graphics/geometry.py","tests/test_graphics.py"],"related":["assets.sprite.rect","assets.sprite.atlas","animation.transform.matrix"]} -->
# Sprite 轴心与非对称裁剪

<a id="trimmed"></a>
## 同向、原比例的裁后图

**用原矩形还原轴心，减掉左下裁剪量，再把 Y 轴改为向下。** 设原矩形宽高为 W、H，归一化轴心为 (u,v)，从左和下分别裁去 L、B，解码图宽高为 w、h。以裁图左上边界为原点，连续像素坐标为

```text
px = u W − L
py = h − (v H − B)
```

L、B 必须对应**实际解码的边界**。对当前 UnityPy/Pillow 路径，设 r 为原矩形，t 为纹理矩形。先确认 textureRectOffset 与 (t.x−r.x, t.y−r.y) 一致，再取 L = round(t.x)−r.x、B = round(t.y)−r.y。宽度按 round(t.x+t.width)−round(t.x) 核对，高度同理。不要把原矩形在纹理中的起点再加进局部坐标，也不要把小数偏移直接混入取整后的画布。

若解码器改变了方向、比例或实际裁切边界，请先查[图集与网格](atlas.md)。像素边界从 0 到 h，最后一行像素的索引才是 h−1。轴心可以在裁图外，保留浮点数，不要夹到图内。

**合成反例**　原图 100×80，轴心 (0.25, 0.75)，左裁 10、右裁 30、下裁 12、上裁 8，解码得到 60×60。原图左下轴心为 (25,60)，裁后左下为 (15,48)，转成左上即 **(15,12)**。旧公式直接乘裁后宽高得到 (15,15)，纵向多 3 px。局部误差随后还会被父级旋转和缩放，禁止按某张成图的偏移作固定补偿。

旧公式成立需要 L = u(W−w) 且 B = v(H−h)。仅在轴心居中时，左右及上下各自对称的裁剪保证这两式成立。复测要同时放入偏心对称裁剪和居中不对称裁剪。

<a id="full"></a>
## 完整画布与二次裁剪

- 完整原矩形已恢复时，轴心为 (uW, (1−v)H)。再次扣除偏移会重复校正。
- 如果自行从解码图左边、上边再裁掉 a、b，保存新轴心 (px−a, py−b)。补透明边反向平移。透明区域没有颜色贡献，仍参与几何定位。
- 图像点 (x,y) 对应局部点 ((x−px)/PPU, (py−y)/PPU)，PPU 必须为正。再应用[翻转与父子矩阵](../animation/matrix.md)。局部零点应落在节点原点。

## 独立验算

[几何模块](../../examples/graphics/geometry.py) 区分显式画布计算和实际 Sprite 的几何检查。仅当局部顶点覆盖整个裁框且像素密度匹配时，网格极值乘 PPU 可独立定位边界，用来核对取整差异。不要用它替代任意 Tight Mesh 的裁剪信息。

用[合成测试](../../tests/test_graphics.py)核对上述前提，再用可授权样本固定世界坐标、时刻和层序，把目标点反投影到遮挡层并对照 Alpha。若前后重新紧裁，不能直接比较两张 PNG 中同一像素。一次遮挡修正只证明所测点，不能据此声称整部动画逐像素正确。
