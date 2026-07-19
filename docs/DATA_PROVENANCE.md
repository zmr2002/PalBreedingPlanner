# 数据来源与可复现边界

## 冻结版本

- Palworld：v1.0.1
- Steam Build ID：24181527
- 发布帕鲁身份：288
- 反查配方：41,617
- 特殊配方：184
- 子代索引桶：286

游戏补丁可能改变参数或特殊配方。因此每个公开数据快照必须以 Steam Build ID 分目录保存，不能用新导出覆盖旧版本。

## 游戏内事实来源

使用 FModel 只读导出以下游戏资产的 JSON 表示：

- `Pal/Content/Pal/DataTable/Character/DT_PalMonsterParameter`
- `Pal/Content/Pal/DataTable/Character/DT_PalMonsterParameter_Common`
- `Pal/Content/Pal/DataTable/Character/DT_PalCombiUnique`

原始 `.pak`、`.utoc`、`.ucas` 和 FModel 导出不进入 Git，也不会被项目脚本修改。

## 普通公式与特殊覆盖

普通结果由游戏数据中的 `CombiRank`、`CombiDuplicatePriority`、`IgnoreCombi` 等字段生成；`DT_PalCombiUnique` 中的明确组合覆盖普通公式。公式推导参考了 [lodenhu 的逆向说明](https://www.lodenhu.com/post/mating-algorithm-formula-derived-through-reverse-derivation-accuracy-not-guaranteed)，但最终规则以本项目脚本、当前构建数据和游戏内实测共同确定。

8 个边界案例均已在 Build 24181527 中完成验证，其中一个案例修正了参考文章在“双亲均为 `IgnoreCombi=true`”时的排除假设。详细记录见 `data/release/24181527/runtime-validation.json`。

## 公开与本地区分

公开仓库保留：

- 可直接用于运行时生成的 CSV；
- 小型校验报告；
- 生成、校验与打包脚本；
- 项目自制 Unreal 资产镜像。

本地忽略：

- 游戏本体及 Modding Kit；
- FModel、UE4SS 和上传器二进制；
- 原始导出与大型中间报告；
- Steam 登录信息和 Workshop 私有状态。
