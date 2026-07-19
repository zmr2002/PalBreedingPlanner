# Steam Workshop 页面草案

## 标题

Pal Breeding Planner

## 简短说明

在游戏内搜索目标帕鲁，并反查所有能够配出它的直接双亲组合。

## 中文说明

Pal Breeding Planner 是一个只在客户端本地运行的游戏内配种查询工具。

### 功能

- 按 F8 打开或关闭查询面板。
- 按游戏当前语言搜索和显示帕鲁名称。
- 选择目标帕鲁后列出全部直接双亲组合。
- 对结果去重并稳定排序。

### 兼容性

- 数据基线：Palworld v1.0.1，Steam Build 24181527。
- 需要 Workshop 版 UE4SS。
- 仅在 Windows Steam 客户端测试。
- 已完成单人游戏验证；联机客户端尚未独立验证。

### 安全范围

本 Mod 不读取或修改存档，不改变配种公式、孵化速度或服务器状态。查询数据随 Mod 一同安装，仅用于本地界面显示。

### 当前限制

- 暂不读取玩家已有帕鲁。
- 暂不生成二级、三级配种路线。
- 游戏更新后可能需要等待数据或兼容性更新。

## English Description

Pal Breeding Planner is an in-game, client-side breeding lookup tool.

### Features

- Press F8 to open or close the planner.
- Search and display Pal names using the current game language.
- Select a target Pal to list all direct parent combinations.
- Deduplicated results with stable ordering.

### Compatibility

- Data baseline: Palworld v1.0.1, Steam Build 24181527.
- Requires the Workshop version of UE4SS.
- Tested on the Windows Steam client in single-player.
- Multiplayer client behavior has not yet been independently validated.

### Scope

This mod does not read or modify saves, change breeding rules, alter incubation speed, or add server-side logic. Its bundled data is used only for the local query interface.

### Current Limitations

- Does not yet prioritize Pals owned by the player.
- Does not yet calculate multi-generation breeding routes.
- Game updates may require a data or compatibility update.

## V0.1.0 更新说明

- 首次公开版本。
- 添加 F8 游戏内配种反查面板。
- 添加本地化名称搜索与显示。
- 包含 288 个帕鲁和 41,617 条已验证配方。
- 支持普通配方与特殊配方。

## 建议标签

- UE4SS
- User Interface
- Utilities
