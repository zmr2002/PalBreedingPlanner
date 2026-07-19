# Lua runtime source

此目录存放人工维护的 UE4SS Lua 源码：

- `main.lua`：F8 热键、ModActor 定位与 Blueprint 事件桥接。
- `breeding_query.lua`：不依赖 Unreal API 的查询、去重、筛选和稳定排序。

配种数据不在此目录手工维护；生成物由 `scripts/generate_lua_breeding_data.py` 写入 `generated/lua/`。
