<!-- knowledge {"id":"cards.model.roundtrip","status":"partial","scope":["桌面 CardModel 与 .phantom","1.67.8 卡表 11070","UnityFS cards TextAsset"],"evidence":["tools/card-editor/card_model.py","tools/card-editor/project_manager.py","tools/card-editor/bundle_packer.py","tests/test_card_roundtrip.py","tests/test_card_bundle.py","tests/test_card_ui.py","tools/card-editor/ui/logic/panel_main.py","tests/test_project_safety.py"],"related":["cards.text.references","assets.bundle.references"]} -->
# 卡牌组件的保留、局部编辑与往返验证

**编辑已有卡时，以读入的完整定义为准。** 模型只暴露部分结构。外层字典的字符串键和根 `Card.$data.Guid` 标识同一张卡，`entity.components` 是有序数组。节点的完整 `$type`、`$data` 及其他字段都可能参与引用或保存。转换成按短类型索引的字典会合并重复项。

## 读写边界

[模型](../../tools/card-editor/card_model.py)把原始结构和可编辑值分别深拷贝，记录初始状态。生成时将实际变更写入原结构的副本。只有新卡从模板起步。已有的场景能力卡即使在编辑器里显示成 BoardAbility，也应保留原来的基类、阵营、价格和额外节点。显示默认值不能用来填补原本缺失的字段。

| 用户动作 | 预期改变 | 同时检查 |
| --- | --- | --- |
| 改费用 | SunCost 的 `$data.SunCostValue.BaseValue` 和外层 `displaySunCost` | 攻血、可用性与技能树不变 |
| 改攻击或生命 | Attack 的 `AttackValue.BaseValue` 或 Health 的 `MaxHealth.BaseValue` 及对应展示值 | 保留 `CurrentDamage` 和其他参数 |
| 改种族或标签 | 内层 Subtypes、Tags 分别存 `subtypes`、`tags`，外层同名字段各有自己的列表 | 内层种族常为数字，外层可为名称。仅按编辑意图同步 |
| 改技能 | 修改目标节点的参数，如 Armor 的 `ArmorAmount.BaseValue` | 保留计数器来源、期限、目标、触发条件、同级节点与未知字段 |
| 改号或克隆 | 检查外键、Card.Guid 和有意变更的资源标识 | 牌组、技能引用、[文案](text.md)和[收藏美术](../assets/references.md#collection)逐项核对 |

`GrantedTriggeredAbilities.$data.a` 是数组。样本中 `g` 为 562 或 564 的授予项分别关联 Repeater、Overshoot。新增或移除已知能力时同步相关展示标签，不能在读入或刷新时排序、去重或重算整表。技能描述与逻辑分别验证。

## 清空、删除和重复项

以已有的非空 Tags 为例，清空 `logic_tags` 应保留组件及其其他字段，只把列表写成空数组。删除整个组件需要核对当次生成的顺序，再按索引使用 `remove_component`。新增完整节点用 `append_component`。不能用空对象代替空数组，也不能把缺失、null、false 和 0 混为一项。

按字段修改时若存在多个可能的目标或计数器，先停下核对原结构。工具拒绝歧义时不要通过删除其他同类节点解除报错。保留未知节点只说明能保存其数据，编辑器和原引擎各自能否解释它还需要证据。

## 反例与复核

旧实现只解析部分能力，再按固定顺序重建。650 个定义中有 290 张至少少一种根组件，涉及 22 张进化卡。即使第二次生成稳定，第一次也可能已经丢失数据。修正后同表两轮均与原定义一致。比较保留列表次序与标量类型，只忽略对象键排列与 JSON 格式。旧工程中已经丢失的数据仍需对照原件恢复。

PySide6 离屏测试逐张加载 650 张卡并执行保存时的控件同步。实际写入和重新打开临时工程只覆盖代表性用例，包括进化卡与含未知字段的复杂技能卡。

在库根运行 `python -B -m unittest discover -s tests -p "test_card*.py"`。例如，下面的模型操作只应改变上表的费用两处。用目标卡的独立副本准备期望结果，再与整张输出及其读回结果比较。

```python
# 在 tools/card-editor 下，card 是含唯一 SunCost 的单张卡牌定义
from card_model import CardModel

model = CardModel.from_json(card)
model.cost += 1
candidate = model.generate_json_dict()[str(model.guid)]
```

[工程保存](../../guides/tool-safety.md)成功后关闭再打开，核对编号与其他卡。Bundle 导出将工程卡按编号整张合入一个明确命名的 cards TextAsset。选择匹配的底包和未占用的输出路径。核对完整卡表及其他 Unity 对象后，再分别验证游戏加载、展示与触发。
