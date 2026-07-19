# Pal Breeding Planner

Palworld 游戏内配种反查 Mod。按 `F8` 打开查询面板，搜索并选择目标帕鲁后，即可查看能够配出该目标的双亲组合。

## 当前状态

- V1 版本：`0.1.0`
- 游戏数据基线：Palworld v1.0.1，Steam Build `24181527`
- 已验证帕鲁身份：288
- 已验证配方：41,617，其中特殊配方 184 条
- 生成器与运行时测试：12 项通过
- UE4SS 加载、F8 开关、搜索、目标选择、配方显示和输入恢复均已在游戏内验证
- Steam Workshop 创建、订阅安装和官方 Mod Loader 加载流程已验证

## 获取 Mod

- Steam Workshop：<https://steamcommunity.com/sharedfiles/filedetails/?id=3767920270>
- 当前发布版本：`0.1.0`

订阅本 Mod 及其 Workshop 版 UE4SS 依赖后，在游戏的 `Options > Mod Management` 中启用 `Pal Breeding Planner`，重新启动游戏即可使用。

## V1 功能

- 通过目标帕鲁反查全部直接双亲组合。
- 使用游戏本地化名称显示帕鲁，读取失败时使用英文回退名。
- 对结果去重并稳定排序。
- 查询仅在客户端本地运行，不读取或修改存档，也不改变游戏配种规则。

## V1 限制

- 需要 Palworld Workshop 版 UE4SS 依赖。
- 数据对应上述游戏构建；游戏更新后需重新验证或生成数据。
- 暂不读取玩家已有帕鲁，不规划二级或三级路线。
- 已完成单人游戏与 Workshop 订阅安装验证；联机客户端仍需独立验证。

项目结构与后续里程碑：

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- [`docs/ROADMAP.md`](docs/ROADMAP.md)
- [`docs/V1_ACCEPTANCE.md`](docs/V1_ACCEPTANCE.md)
- [`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md)
- [`BUILDING.md`](BUILDING.md)

## 仓库边界

本仓库计划只包含本项目原创代码、文档、自制 Unreal 资产镜像和可复现的规范数据。

以下内容不会提交：

- Palworld 游戏本体与原始资产
- Palworld Modding Kit
- Unreal Engine、Wwise SDK、FModel 和上传器
- FModel 原始导出、UE 构建缓存、日志和 Workshop 私有元数据

本项目与 Pocketpair、Epic Games、Audiokinetic 或其他第三方没有官方隶属关系。

## 本地工作目录

第三方依赖仍保存在仓库根目录下的本地忽略目录中，例如：

```text
modding/PalworldModdingKit/
tools/
data-source/
```

自制 Unreal 资产通过白名单同步脚本在本地 Modding Kit 与 `unreal/` 镜像之间复制。

## 许可证

尚未选择。公开 GitHub 仓库前由项目所有者决定。
