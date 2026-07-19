# Palworld v1.0.1 / Steam Build 24181527

这是首版 Mod 使用的、经过验证的公开数据快照。文件由项目脚本生成，不应手工编辑。

## 内容

- `Pals.csv`：288 个规范化配种身份。
- `BreedingRecipes.csv`：41,617 条可反查配方，其中普通公式 41,433 条、特殊配方 184 条。
- `BreedingRecipeBuckets.csv`：按子代 ID 建立的 286 个运行时索引桶。
- `validation-report.json`：引用、重复和字段完整性校验。
- `runtime-index-report.json`：索引编码与数量校验。
- `runtime-validation.json`：8 个游戏内实测案例。

## 适用范围

- 游戏版本：v1.0.1
- Steam Build ID：24181527
- 适用：普通蛋糕、无改变结果的额外道具、非突变配种。
- 不保证：突变或会改变配种结果的特殊道具。

更完整的来源、规则与复现边界见 [`docs/DATA_PROVENANCE.md`](../../../docs/DATA_PROVENANCE.md)。

## 生成物边界

本目录只保留发布所需数据和小型验证报告。原始 FModel 导出、中间候选表和逐组合公式调试报告不纳入 Git；它们可由本地数据源重新生成。
