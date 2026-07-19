# Blueprint / Lua 桥接契约

## 目标

配方数据解析、查询、去重和稳定排序由 Lua 完成。Blueprint 只负责 Widget 生命周期、显示名称解析和逐行创建 UMG 内容。

`WBP_BreedingPlanner.AddRecipeFromEncodedString` 可以继续完成并保留，适合作为 Blueprint 备用实现或调试入口。新的 Lua 主路径不依赖该函数，因此它是否完成不会阻塞主路径验证，也没有删除要求。

## ModActor 接口

资产：`/Game/Mods/BreedingPlanner/ModActor`

必须保留：

```text
ToggleBreedingPlanner()
```

F8 由 Lua 注册。触发后，Lua 只接受类路径精确匹配的 `ModActor_C`，再调用该函数。

## WBP_BreedingPlanner 接口

资产：`/Game/Mods/BreedingPlanner/WBP_BreedingPlanner`

### Blueprint 发往 Lua

```text
BreedingPlanner_QueryTarget(ChildId: String)
```

目标列表选中一项后调用此自定义事件。事件名由 UE4SS `RegisterCustomEvent` 捕获；Blueprint 图中不需要拆分配方字符串。

### Lua 回调 Blueprint

```text
BreedingPlanner_ClearRecipeRows()

BreedingPlanner_AddRecipeRow(
  ParentAId: String,
  ParentAGender: String,
  ParentBId: String,
  ParentBGender: String,
  IsSpecial: Boolean
)

BreedingPlanner_FinishRecipeRows(
  ChildId: String,
  RecipeCount: Integer
)
```

调用顺序固定：一次 Clear、零到多次 Add、一次 Finish。

`BreedingPlanner_AddRecipeRow` 使用现有 `ResolvePalDisplayName` 解析双亲本地化名称，再创建 `WBP_BreedingPlannerRecipeRow`。普通配方的性别值为 `None`；特殊配方可能为 `Male` 或 `Female`。

## 错误边界

- 找不到 ModActor 时 F8 只写日志，不访问无效对象。
- Widget 类路径不匹配时查询事件被忽略，避免与其他 Mod 的同名事件串线。
- 缺少任一回调函数时不进行半次列表更新，并在 UE4SS 日志中给出原因。
- 每次查询都先清空旧结果，完成后写入实际结果数量。
