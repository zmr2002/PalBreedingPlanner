# Unreal asset mirror

此目录仅镜像本项目在 Modding Kit 中创建的资产：

```text
Content/Mods/BreedingPlanner/
```

不要把整个 Modding Kit 复制到这里。`.uasset` 和 `.umap` 使用 Git LFS。

同步必须使用：

- `scripts/sync_from_moddingkit.ps1`
- `scripts/sync_to_moddingkit.ps1`

两个脚本都只复制白名单目录，不删除目标中的其他文件。
