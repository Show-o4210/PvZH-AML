<!-- knowledge {"id":"animation.clip.curve","status":"partial","scope":["pvzh-generic-2d","AnimationClip","AM-v7"],"evidence":["Library-docs/14.动画资源提取/examples/extract_animation_mov.py","examples/graphics/sprites.py","Library-docs/06.动画修改/开发记录/2026-12-04-新卡音画实验结论与后续验收.md"],"related":["animation.transform.matrix","animation.render.order","animation.tools.support"]} -->
# AnimationClip 的曲线、时间与 Sprite 换帧

**关键帧按秒保存。30 fps 不要求所有键落在整数帧。旧式 m_PPtrCurves 为空也不能判定没有 Sprite 切换。** 对已调查的通用 2D 片段，还要查绑定表、标量数据和对象引用映射。

## 先确定要播放的片段

从角色根找到 Animator，核对控制器及 AnimatorOverrideController 的原片段与替代片段。路径相对动画根计算，改名、插入父级或重挂节点都可能改变绑定。读出路径哈希时对照实际层级，保留未匹配项。缺少明确绑定而枚举到的片段只作候选。某个模板有 17 个动作不能推导所有角色都需要 17 个相同前缀的动画。

## 绑定与标量

[公开求值器](../../examples/graphics/sprites.py)处理的路径如下。它重建单片段姿态，不模拟整个 Animator 状态机、混合与事件调度。

1. 用 `m_ValueArrayDelta` 的起值建立标量数组，按流、稠密、常量通道的布局填值。连续流段按相对时间 Δt 计算 ((a·Δt+b)·Δt+c)·Δt+d，离散段保持当前键的值。哨兵记录用于格式控制，不应当成可播放帧。稠密通道要核对起始时间和采样间距，公开实现按距 m_BeginTime 的秒差乘采样率后就近取帧。这种近似不能证明与引擎插值相同。
2. 依次消费 `genericBindings`。当前实现对 Transform 的位移、四元数、缩放和欧拉角分别消费 3、4、3、3 个标量。跳过未知路径时仍需推进游标，消费量和通道数不符时先排查布局。欧拉角预览只取 Z。
3. 对 SpriteRenderer 的引用绑定（typeID 212，isPPtrCurve），按映射索引到 `pptrCurveMapping` 取 PPtr，再[解析目标文件](../assets/references.md)。明确的空指针表示该时刻无图，公开求值器会拒绝越界索引，缺依赖时即便能导出也应记为不完整。不能在两张 Sprite 的编号间做连续插值。
4. 把激活、启用、颜色和 Alpha 等通道应用到对应时刻。默认 Sprite 为空的节点，可能先隐藏、后被赋图、再切空。只改默认图不足以编辑这种换帧动作。按[显隐与排序](render.md)复核最终结果。

## 时间反例与改时长条件

v7 全量包中 autotagged 的静态抽查集包含 5,339 段。旧式 m_PPtrCurves 非空为 0 段，1,418 段含上述 Renderer 引用绑定。存在绑定仍不等于实际换过两张可见图。4,666 段 30 fps 片段中，至少 38 段存在落在非整数帧的有效流键。按键时间处于片段内部、含数据且距最近整数帧超过 0.01 帧计，每段至多计一次。以上是资源数据摘要，未测引擎逐帧结果。

例如 0.083333336 秒对应 30 fps 下约第 2.5 帧。保留该时间，在前后时刻各采样一次。强制吸附到第 2 帧或第 3 帧会改变切换时机。预览的采样间距由输出策略决定，不反写原键。

若把相对时间轴拉长 k 倍（k > 0），要保持相同相位的值，令新多项式为 f(t/k)。三次、二次、一次系数分别除以 k³、k²、k，常数不变，保持样本数量的稠密采样率除以 k。还要核对时间原点、区间端点、斜率、事件、哨兵、路径与帧引用。该数学关系适用于对应多项式，AM 的有限模板有此类处理，未证明任意压缩旋转或离散模板能改写。公开提取器不提供此写回能力，详见[能力对照](support.md)。
