# 开发环境与构建

## 必需开发环境

- Windows 10/11 64 位
- Git 2.39 或更高版本
- Git LFS 3.x
- Python 3.11 或 3.12（64 位，包含 Python Launcher）
- Unreal Engine 5.1.x
- Visual Studio 2022 C++ 工具链与项目所需的 .NET Framework 4.8 SDK
- Palworld Modding Kit 及其匹配的 Wwise 2021.1.11 集成
- Palworld Workshop 版 UE4SS 依赖

第三方程序和游戏资产不属于本仓库。路径通过命令参数或 `PAL_MODDING_KIT_ROOT` 环境变量提供。

## 生成与测试数据

```powershell
python scripts/generate_lua_breeding_data.py
python -m unittest discover -s tests -v
```

生成器默认读取 `data/release/24181527`，输出到 `generated/lua`。每次生成都会验证引用、重复、性别值和 8 个游戏内案例。

## 同步 Unreal 资产

从本地 Modding Kit 保存到仓库镜像：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/sync_from_moddingkit.ps1 `
  -ModdingKitRoot "<PalworldModdingKit目录>"
```

从仓库镜像恢复到本地 Modding Kit：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/sync_to_moddingkit.ps1 `
  -ModdingKitRoot "<PalworldModdingKit目录>"
```

两个脚本只处理 `Content/Mods/BreedingPlanner`，不会删除目标目录中的其他文件。执行同步前应保存并关闭 Unreal Editor。

## 打包 LogicMod

在 Unreal Editor 中确认以下 Primary Asset Label 设置：

- 资产：`Content/Mods/BreedingPlanner/PAL_BreedingPlanner`
- `Cook Rule`：`Always Cook`
- `Label Assets in My Directory`：启用
- `Chunk ID`：`1`

随后选择 `Platforms > Windows > Shipping > Package Project`。默认构建脚本期望打包结果位于：

```text
build/ue-package/Windows/Pal/Content/Paks/pakchunk1-Windows.pak
```

若实际位置不同，可在下一步通过 `-LogicModPath` 显式传入。

## 生成本地开发包

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build_dev_package.ps1
```

指定其他 LogicMod 路径：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build_dev_package.ps1 `
  -LogicModPath "<pakchunk1-Windows.pak 的路径>"
```

默认输出到被 Git 忽略的 `local/dev-package/BreedingPlanner`，其中包含：

```text
BreedingPlanner/
├─ Info.json
├─ LogicMods/BreedingPlanner.pak
├─ Scripts/main.lua
├─ Scripts/breeding_query.lua
├─ Scripts/breeding_data.lua
└─ build-manifest.json
```

脚本会验证生成数据哈希、LogicMod 是否存在以及输出目录是否混入意外文件。`Info.json` 的作者字段仍是公开模板占位符，正式上传前必须替换。

## 本地安装测试

正式发布前，将 `LogicMods/BreedingPlanner.pak` 和 `Scripts/` 按 `Info.json` 的安装规则安装到测试环境，并确认：

- UE4SS 识别 `/Game/Mods/BreedingPlanner/ModActor`。
- 日志出现数据版本与构建号。
- F8 可打开和关闭面板。
- 搜索、选择目标和配方结果均正常。
- 关闭面板后鼠标和游戏输入恢复。

不要把本机安装目录、日志、Workshop ID 或上传缓存提交到仓库。
