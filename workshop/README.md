# Workshop packaging metadata

此目录存放可公开的 Workshop 模板与说明。

不得提交：

- `.workshop.json`
- Published File ID
- Steam 账号信息
- 本地上传缓存
- 打包出的 `.pak`、`.dll` 或其他二进制发布物

本地开发包由 `scripts/build_dev_package.ps1` 生成到被 Git 忽略的
`local/dev-package/BreedingPlanner`。上传目录包含 `Info.json`、`LogicMods/`、
`Scripts/` 和构建哈希清单。

上传前必须：

1. 将 `Info.json` 中的 `Author` 占位符替换为项目所有者确认的名称。
2. 准备 `thumbnail.png`，并确认其满足当前上传器的格式与大小限制。
3. 检查版本号、游戏兼容版本、UE4SS 依赖和可见性。
4. 首次先以隐藏状态上传，完成订阅安装测试后再公开。

不得把 Workshop ID、Steam 登录信息或上传器生成的本地元数据复制回仓库。
