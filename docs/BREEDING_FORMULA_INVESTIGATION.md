# Palworld v1.0.1 配种公式调查说明

## 当前结论

“通过内置种族分数计算子代”的判断是正确方向，但仅有平均分公式仍不足以准确覆盖 Palworld 1.0。

本机 Modding Kit 类型定义已经确认以下字段存在：

| 数据 | 已确认字段 | 可能作用 |
| --- | --- | --- |
| 帕鲁参数行 | `CombiRank` | 普通配种计算使用的种族分数 |
| 帕鲁参数行 | `CombiDuplicatePriority` | 同分或同距离候选的决胜依据之一 |
| 帕鲁参数行 | `IgnoreCombi` | 普通公式子代候选的排除条件 |
| 特殊组合行 | `ParentTribeA/B` | 特殊组合的双亲种族 |
| 特殊组合行 | `ParentGenderA/B` | 特殊组合可能要求的性别 |
| 特殊组合行 | `ChildCharacterID` | 命中特殊组合后的固定子代 |
| 游戏设置 | `Combi_MutationRate` | 1.0 配种突变概率相关参数 |
| 游戏设置 | `Combi_MutationRankCoefficient` 等 | 突变结果和分数差相关参数 |
| 配种道具效果 | `CombiRankBonus` | 道具可能改变计算使用的种族分数 |

这些是类型结构证据，不代表已经取得 v1.0.1 的实际数值或完整函数体。

2026-07-18 更新：已采用 LodenHu 于 2026-07-11 发布的逆推分层规则作为候选算法。该规则与本地字段结构大体一致；游戏内验证同时证明其中“双 `IgnoreCombi` 父母排除精确 target 子代”的规则不适用于构建 `24181527`，因此项目生成器采用文章规则加本地实测修正。

规则来源：<https://www.lodenhu.com/post/mating-algorithm-formula-derived-through-reverse-derivation-accuracy-not-guaranteed>

## 当前构建实际导出结果

构建 `24181527` 的三份 JSON 已于 `2026-07-16` 完成解析：

| 项目 | 数量 |
| --- | ---: |
| `DT_PalMonsterParameter_Common` 原始参数行 | 753 |
| 有正式图鉴编号且采用规范角色行的已发布帕鲁 | 288 |
| `IgnoreCombi=false` 的普通公式子代候选 | 260 |
| `IgnoreCombi=true` 的已发布帕鲁 | 28 |
| `DT_PalCombiUnique` 原始特殊行 | 258 |
| 双亲和子代均引用已发布帕鲁的特殊行 | 185 |
| 规范化去重后的有效特殊行 | 184 |
| 引用未发布或内部种族而被隔离的特殊行 | 73 |
| 带明确父母性别条件的有效特殊行 | 2 |

`BluePlatypus` 的角色 ID 与 `Blueplatypus` 种族 ID 只有大小写差异，证明父母字段的 Tribe ID 和子代字段的 Character ID 必须通过映射连接，不能直接当作同一字符串。

两条性别规则为：

```text
CatMage（雄） + FoxMage（雌） -> FoxMage_Dark
CatMage（雌） + FoxMage（雄） -> CatMage_Fire
```

因此最终配方数据已经增加 `ParentAGender` 与 `ParentBGender`，否则这两条规则会被错误合并。

## 待验证的候选流程

公开的近期逆向资料给出的候选流程大致是：

```text
输入双亲
  → 先查 DT_PalCombiUnique
  → 命中则返回固定子代
  → 否则处理同种自交
  → 计算目标分数
  → 从允许成为子代的帕鲁中选择最接近者
  → 同距离时应用优先级、变体和其他规则
  → 1.0 可能再处理突变或配种道具影响
```

常见的候选目标分数写法为：

```text
target = floor((rankA + rankB + 1) / 2)
```

这条公式目前只能作为**待验证假设**，不能直接写进最终 Mod。尤其需要确认：

- `+1` 和 `floor` 在 v1.0.1 中是否仍适用于所有普通组合。
- 距离相同时到底选择较高还是较低的 `CombiRank`。
- `CombiDuplicatePriority` 在何种情况下参与决胜。
- `ZukanIndexSuffix` 为 `B` 的亚种/变体如何进入候选池。
- `IgnoreCombi=true` 是否可以当亲本、是否一定不能当普通公式子代。
- Boss、Raid、Tower、内部测试行如何排除。
- 同种自交是否总是返回自身。
- 性别是否只影响特殊组合，还是普通组合也有例外。

## `BP_PalGameSetting` 函数调查结果

启用 FModel 的脚本字节码序列化后，当前构建的 `BP_PalGameSetting` 只导出了四个 Blueprint 函数：

```text
CalcCaptureRate
CalcExpeditionBonusExp
GetEnemyMarkScale
GetWeakScale
```

该资产包含突变参数、突变蛋 ID 和 `DA_BreedingItemEffectData` 引用，但没有普通配种子代计算函数。Modding Kit 中的核心类 `UPalCombiMonsterParameter` 也只有空壳声明，说明实际算法位于未反射的原生游戏代码中，不能继续依赖 FModel 导出 Blueprint 字节码。

SDK 同时确认 `APalCheatManager::GenerateCombiMonster()` 被标记为 `Exec` 控制台命令。下一阶段先确认控制台是否可用，再评估该命令是否能安全输出官方组合数据；在未查明副作用前不直接执行。

实际游戏控制台快捷键未生效，因此没有修改游戏目录强行开启控制台。公式验证改为“本地数据生成 + 极少量高信息边界组合实测”。

### 第一条实测证据

```text
PinkCat + SheepBall
target = 2905
等距离候选：Monkey(2900) / DreamDemon(2910)
游戏显示结果：魅魔
```

结果支持文章的“同为 B 或同为非 B 时，平局一般选择更大 CombiRank”，并否定了旧生成器的“较小 CombiDuplicatePriority 优先”。按新规则重算后，总配方数仍为 `41,617`，但有 `24,026` 条父母组合的预测子代发生变化，说明这不是小修正。

### 第二条实测证据

```text
BlueDragon + PinkCat
target = 2295
等距离候选：LazyCatfish(2290, 非 B) / BluePlatypus_Fire(2300, B)
游戏显示结果：趴趴鲶（LazyCatfish）
```

结果支持文章的“高 rank 双亲遇到 B/非 B 混合平局时优先非 B”规则。

### 完整批次的后续证据

```text
BluePlatypus + BluePlatypus_Fire -> 海月仙（JellyfishFairy），通过
Carbunclo + MimicDog -> 雪墩墩（SmallYeti），通过
ElecPanda + MimicDog -> 连理龙（SakuraSaurus），修正规则后通过
CatMage雄 + FoxMage雌 -> 幽巫狐（FoxMage_Dark），通过
CatMage雌 + FoxMage雄 -> 炽巫猫（CatMage_Fire），通过
```

`ElecPanda(1020) + MimicDog(1740)` 的 target 恰好为 `1380`，而 `SakuraSaurus` 的 rank 也是 `1380`。实测“连理龙”证明，双方均为 `IgnoreCombi=true` 时，精确 target 的非 B 子代仍然有效。生成器已加入回归测试固定这条结论。

原案例 6 的内部 ID 到中文名称映射写错：`CaptainPenguin` 应为“企丸王”，`SamuraiDog` 应为“宗铭丸”，而不是“君王美露帕 + 汪宗师”。用户按错误名称得到的“碧海龙”属于另一组父母，已记为无效尝试而非公式失败。随后以正确双亲“企丸王 + 宗铭丸”重测得到“莉欧莉涅”，即预测的 `ClioneTwins`，因此最后一个全 B 最近档回退分支通过。

截至 2026-07-18，8 个计划案例全部完成：7 个直接支持分层规则，1 个（双方 `IgnoreCombi`）形成当前构建的实测修正。V1 确定性普通配种规则现冻结于 Steam 构建 `24181527`，正式 CSV 可以进入 Unreal 数据导入准备阶段。

## 为什么 1.0 不能只照搬旧公式

本地类型中出现了新的突变和配种道具相关参数：

```text
Combi_MutationRate
Combi_MutationRankCoefficient
Combi_MutationRankDiffPenalty
Combi_MutationRandomCoefficient
Combi_MutationMinTalent
Combi_MutationInitialRank
CombiRankBonus
```

这意味着 V1 需要区分：

1. **标准确定性结果**：普通蛋糕、无额外道具时由基础公式和特殊组合决定的主要子代。
2. **概率性突变结果**：可能只在一定概率或条件下出现，不适合混入“保证配出”的父母方案列表。
3. **道具修正结果**：使用特定配种物品后才改变的结果。

在缺少实际设置资产的情况下，V1 只显示“标准结果”和“特殊固定组合”。突变和配种道具单独标注为待调查，不作为必然配方展示。

## 数据生成方案

```text
DT_PalMonsterParameter.json
  → 过滤合法帕鲁行
  → 保留 ID、Tribe、CombiRank、DuplicatePriority、IgnoreCombi 等

DT_PalCombiUnique.json
  → 规范化双亲顺序
  → 保留性别条件和固定子代

公式实现 + 特殊组合覆盖
  → 枚举合法父母对
  → 生成标准结果
  → 与已知游戏内结果进行抽样验证

验证通过
  → Pals.csv
  → BreedingRecipes.csv
  → validation-report.json
```

最终 Mod 仍可使用预生成的 `BreedingRecipes.csv`，不必在 Blueprint 中实时计算几万次公式。保留公式生成器的价值是：游戏更新后只需重新导出两张源表并运行脚本，而不是人工维护组合清单。

## 验证标准

公式脚本必须至少通过：

- 特殊组合优先于普通公式。
- 父母顺序互换结果不变，除非性别条件明确要求。
- 同一对父母不会生成重复结果。
- `IgnoreCombi`、Boss、Raid、Tower 和内部行过滤有报告可查。
- 对若干普通组合、同分组合、亚种组合和特殊组合进行游戏内实测。
- 所有生成结果引用的 Pal ID 都存在于当前构建的参数表。

在这些验证完成前，任何网络计算器只能作为交叉检查，不能作为项目的权威数据来源。
