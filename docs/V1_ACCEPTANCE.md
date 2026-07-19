# V1 验收记录

## 基线

- Mod 版本：0.1.0
- 验收日期：2026-07-19
- 游戏版本：Palworld v1.0.1
- Steam Build ID：24181527
- 平台：Windows 64 位 Steam 客户端
- 运行时依赖：Palworld Workshop 版 UE4SS

## 数据与自动测试

- 帕鲁：288
- 配方：41,617
- 特殊配方：184
- Python 单元测试：12 项通过
- 生成数据具备来源哈希和确定性输出校验

## 游戏内验收

- UE4SS 成功识别 `/Game/Mods/BreedingPlanner/ModActor`。
- Lua 运行时成功加载对应游戏版本与构建号的数据。
- F8 可重复打开和关闭查询面板。
- 搜索框、目标选择和双亲组合结果列表工作正常。
- 多个普通、特殊和低结果数目标均返回有效结果。
- 关闭面板后鼠标状态和游戏输入恢复正常。
- 运行日志未发现 BreedingPlanner 错误。
- 单人游戏测试未发现存档或服务器状态变更。
- Workshop 隐藏项目可正常订阅、下载和安装。
- 官方 Mod Loader 正确安装 LogicMod 与 Lua 文件并启用 `BreedingPlanner`。
- Workshop 安装后的文件哈希与本地验收版本一致。
- Workshop 安装版本在游戏内可正常打开和查询。

## 发布前仍需验证

- 联机客户端中的本地界面与查询行为。
- 后续 Palworld 更新后的数据与加载兼容性。
