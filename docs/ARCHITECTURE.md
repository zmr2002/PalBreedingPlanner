# 项目架构

## 设计目标

V1 在游戏内提供目标帕鲁反查：选择目标后列出所有可得到该目标的双亲组合。查询只发生在客户端，不修改存档、配种公式或服务器状态。

## 模块边界

```text
游戏数据只读导出（本地忽略）
  -> Python 生成与校验
  -> data/release/<Steam Build ID>/
  -> Lua 运行时数据生成
  -> generated/lua/
  -> UE4SS Lua 查询与热键
  -> ModActor / UMG 薄界面桥接
```

### 数据层

- `scripts/`：解析、生成、校验和同步脚本。
- `data/release/`：按 Steam Build ID 冻结的规范数据和验证报告。
- `generated/lua/`：由规范数据机械生成的 Lua 表，不手工维护。

### 运行时层

- `src/lua/`：F8 热键、查询索引、筛选、排序和 UE 调用桥接。
- 查询和配方字符串解析由 Lua 完成，避免在 Blueprint 中维护大型字符串处理图。
- 运行时只读取随 Mod 发布的数据，不扫描或修改游戏存档。

### Unreal 层

- `unreal/Content/Mods/BreedingPlanner/`：项目自制 `.uasset` 镜像。
- UMG 负责布局、输入框、候选列表、结果列表和视觉状态。
- `ModActor` 只保留生命周期、Widget 创建/显示以及 Lua 可调用入口。
- `.uasset` 使用 Git LFS；Modding Kit 本体不进入仓库。

### 打包层

- `workshop/`：公开上传模板和说明。
- 本地 Workshop ID、登录状态、构建产物和上传器均被排除。

## 版本原则

- 数据快照永不被新补丁原地覆盖；新游戏构建创建新目录。
- 生成文件必须能由脚本重建，并附带数量与一致性校验。
- Unreal 资产只允许通过白名单同步脚本进入或离开仓库镜像。
- 正式版本必须记录支持的游戏版本、Steam Build ID 和 UE4SS 依赖版本。
