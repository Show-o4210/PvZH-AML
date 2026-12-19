# Demo：扩展属性自定义卡 90001–90005

<a id="重建-card_data"></a>
<a id="校验--推送示例"></a>

> **历史错误示例，停止作为安装或重建指南。** v3b 曾导致真机白屏退出，见[变更记录](../../docs/CHANGELOG.md)。旧克隆命令只生成一张卡，无法复原下表。旧校验与推送指向不同文件。请勿将这套库存示例配给单卡输出。单卡研究只参考[输入保护说明](../../README.md#单卡克隆的输入保护)。

在官方 `card_data` 上克隆多张模板，改 **Guid / prefab / 三维属性 / 稀有度 / 职业色 / 阵营 / 系列 / 水生·并肩** 等字段，验证扩展属性能否加载。

当时另有脚本 `scripts/make_extended_demo_cards.py`，本轮未验证其输出与安全性。

> **公开 Git 树**：仅含 JSON / 本说明；UnityFS `card_data_5` 与完整 dump 在作者本地工作区，需自备官方缓存后用脚本生成。

## 文件

| 文件 | 说明 |
|------|------|
| `inventory_extra.json` | 拥有示例 ID 的 extra |
| `card_data_snippet.json` | 旧文提及的字段摘录，当前目录缺失 |
| `card_data_5`（仅完整工作区） | 注入扩展卡的 UnityFS |

## 五张扩展卡一览

| ID | 模板 | 攻/血/费 | 稀有 | 色 | 阵营 | 系列 | 特殊 |
|----|------|----------|------|----|------|------|------|
| 90001 | 10 | **9/9/1** | 4 | MegaGro | Plants | Silver | 基础克隆 |
| 90002 | 1 | **5/5/3** | 2 | Guardian | Plants | Gold | **isAquatic** |
| 90003 | 2 | **2/12/4** | 0 | Hearty | **Zombies** | Gold | 坦克僵尸 |
| 90004 | 10 | **8/1/2** | 1 | Kabloom | Plants | Set2 | 玻璃炮 |
| 90005 | 10 | **6/6/7** | 5 | Solar | Plants | Event | **isTeamup** + 高费 |

每张 `prefabName` 均唯一（`mod-ext-9000x-…`），tag 含 `modcard9000x` / `mod_extended`。
## 设备路径

```text
.../files/cache/bundles/files/cards/card_data_5
.../files/cache/mod/inventory_extra.json
```

## 历史重建与校验错误

旧命令从 10 克隆到 90001，漏掉 90002–90005。旧校验读取 examples/demo_card 下的库存，旧推送却读取 dist/card_mods 下的另一份文件。若在隔离研究中重新制作，须逐个核对实际输出卡表的外层 ID、内层 Guid、资源映射与同一份库存文件的引用。

## 依赖

- Mod Base：`dist/libil2cpp.so`（**v3b 简化 merge**：读 JSON + `AddCardToInventory`）
- 游戏需能加载该版本 `card_data_5` 缓存

<a id="游戏内如何认"></a>

## 当时的识别线索

1. 登录后进**收藏/组卡**  
2. 找 **费用 1、攻击 9、生命 9** 的植物单位（贴图可能仍像豌豆，因 prefab 无独立美术）  
3. 或靠 debug/过滤：tag `modcard90001` / id 90001  

> 文本、拥有权与战斗数值须分别验证。
