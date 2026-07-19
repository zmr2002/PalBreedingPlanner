# UE 资产契约（V1）

以下资产在 `<项目目录>\modding\PalworldModdingKit\Pal.uproject` 中创建。启动脚本可能临时建立短路径盘符以规避 Unreal 的路径长度问题；仓库文档不依赖某个固定盘符。

```text
Content/Mods/BreedingPlanner/
  ST_BreedingPlannerPal
  ST_BreedingPlannerRecipe
  ST_BreedingPlannerRecipeBucket
  DT_BreedingPlannerPals
  DT_BreedingPlannerRecipes
  DT_BreedingPlannerRecipeBuckets
  WBP_BreedingPlanner
  ModActor
```

## Struct 字段

`ST_BreedingPlannerPal`：`PalId`（String）、`InternalKey`（String）、`EnglishFallbackName`（Text）。

`ST_BreedingPlannerRecipe`：`ChildId`（String）、`ParentAId`（String）、`ParentAGender`（String）、`ParentBId`（String）、`ParentBGender`（String）、`IsSpecial`（Boolean）。

`ST_BreedingPlannerRecipeBucket`：`EncodedRecipes`（String）、`RecipeCount`（Integer）。这是运行时索引行；完整的 `DT_BreedingPlannerRecipes` 继续保留作数据审计，实际点击目标时使用 `DT_BreedingPlannerRecipeBuckets` 按 `ChildId` 直接取行。

## 固定事件名

UE4SS LogicMods 要求模组目录中用于自动生成的 Actor 资产必须精确命名为 `ModActor`。此前的开发名 `BP_BreedingPlannerModActor` 已废弃；父类仍为普通 `Actor`。最终包必须命名为 `BreedingPlanner.pak`，与 `/Game/Mods/BreedingPlanner/` 目录名一致，否则 UE4SS 会报告 `Class for ModActor was invalid`。

在 `ModActor` 创建公开自定义事件 `ToggleBreedingPlanner`。Lua 热键桥接只调用此事件；不要在 V1 中改名。

## V1 查询规则

1. 输入框按当前显示名称筛选候选帕鲁。
2. 选择目标后，以 `ChildId` 作为行名直接读取 `DT_BreedingPlannerRecipeBuckets`；完整的 `DT_BreedingPlannerRecipes` 只用于审计，不在点击时遍历。
3. 用 `DT_BreedingPlannerPals` 取得父母显示名称；优先游戏原生本地化名，失败才用 `EnglishFallbackName`。
4. 对父母显示名排序；同名时以稳定 ID 排序；去除相同“双亲 + 性别条件”组合。
5. 打开面板时设为 UI 输入并显示鼠标；关闭时恢复游戏输入。

特殊配方若要求性别，结果行必须显示为例如 `焰巫狐（雄） + 暗巫猫（雌）`。普通配方不显示性别标记。

## 已确认的游戏原生名称接口

Modding Kit 源码已确认以下两个节点均暴露给 Blueprint：

```text
Pal Utility -> Get Database Character Parameter
Pal Database Character Parameter -> Get Localized Character Name
```

调用流程：

```text
World Context
  -> Get Database Character Parameter
  -> Get Localized Character Name(CharacterID = CSV 中的 PalId)
  -> FText（跟随当前游戏语言）
```

这意味着 V1 不需要把中文、英文、日文等名称硬编码进 CSV。`EnglishFallbackName` 仅在数据库对象或本地化文本读取失败时使用。Modding Kit 的 `.cpp` 函数体是发行用空壳，但 `.h` 中的 `UFUNCTION(BlueprintCallable, BlueprintPure)` 保证蓝图节点存在；正式游戏运行时由游戏自身实现提供结果。

## 进入 UE 的第一个检查点

第一次操作只完成以下目标，不立即导入 CSV：

1. 运行 `PalBreedingPlannerDev\tools\Launch-PalModdingKit-Editor.cmd`。
2. 脚本会在需要时建立临时短路径映射，并直接调用 UE 5.1 的 `UnrealEditor.exe`。
3. 等待着色器与资产发现结束。

短路径映射只用于缩短 Unreal 生成头文件与编译中间文件的路径，不会复制或移动项目。不要通过映射盘中的 `Pal.uproject` 调用 `UnrealVersionSelector` 生成工程文件：UE 5.1 可能因此错误判断 `CommonGame` 插件归属。专用脚本直接启动已经编译好的 PalEditor，不走这条旁路。
