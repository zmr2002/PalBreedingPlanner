# V1 数据契约

最终导入 Unreal DataTable 的文件由转换器写入 `data\\generated\\`，使用 UTF-8（无 BOM 或 UTF-8 BOM 均可）。`Name` 是 Unreal DataTable 行名，必须唯一。

## `Pals.csv`

| 列 | 类型 | 说明 |
| --- | --- | --- |
| `Name` | string | 稳定行名，例如 `Pal_0001` |
| `PalId` | string | 查询和配方引用的稳定 ID |
| `InternalKey` | string | 游戏内部键，不显示给玩家 |
| `EnglishFallbackName` | string | 仅在原生本地化名不可读取时显示 |

## `BreedingRecipes.csv`

| 列 | 类型 | 说明 |
| --- | --- | --- |
| `Name` | string | 稳定行名，例如 `Recipe_000001` |
| `ChildId` | string | 目标帕鲁的 `PalId` |
| `ParentAId` | string | 双亲之一的 `PalId` |
| `ParentAGender` | string | `None`、`Male` 或 `Female`；`None` 表示不限性别 |
| `ParentBId` | string | 双亲之一的 `PalId` |
| `ParentBGender` | string | `None`、`Male` 或 `Female`；`None` 表示不限性别 |
| `IsSpecial` | bool | 特殊组合为 `true`；通用公式推导为 `false` |

## 不可变规则

- UI 查询只按 `ChildId` 筛选；不读取存档或帕鲁终端。
- 父母 A/B 必须把 ID 和性别作为一个整体规范化，避免正反重复且不能丢失性别方向。
- `IsSpecial=true` 的配方不能被通用公式产生的同键记录覆盖。
- 普通公式配方的两项性别均为 `None`；特殊表中的性别条件必须原样保留。
- 显示名称优先使用游戏原生 FText；CSV 绝不承载中文、日文等固定显示名称。
