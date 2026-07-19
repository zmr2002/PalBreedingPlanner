[CmdletBinding()]
param(
    [string]$ModdingKitRoot,
    [string]$RepositoryRoot
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($RepositoryRoot)) {
    $RepositoryRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
}
if ([string]::IsNullOrWhiteSpace($ModdingKitRoot)) {
    if (-not [string]::IsNullOrWhiteSpace($env:PAL_MODDING_KIT_ROOT)) {
        $ModdingKitRoot = $env:PAL_MODDING_KIT_ROOT
    }
    else {
        $ModdingKitRoot = Join-Path $RepositoryRoot 'modding\PalworldModdingKit'
    }
}

$RepositoryRoot = [System.IO.Path]::GetFullPath($RepositoryRoot)
$ModdingKitRoot = [System.IO.Path]::GetFullPath($ModdingKitRoot)
$relativeAssetPath = 'Content\Mods\BreedingPlanner'
$source = [System.IO.Path]::GetFullPath((Join-Path $ModdingKitRoot $relativeAssetPath))
$target = [System.IO.Path]::GetFullPath((Join-Path $RepositoryRoot ('unreal\' + $relativeAssetPath)))

function Assert-ChildPath {
    param([string]$Child, [string]$Parent, [string]$Label)
    $parentWithSeparator = $Parent.TrimEnd('\') + '\'
    if (-not $Child.StartsWith($parentWithSeparator, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "$Label is outside the allowed root: $Child"
    }
}

Assert-ChildPath -Child $source -Parent $ModdingKitRoot -Label 'Source asset path'
Assert-ChildPath -Child $target -Parent $RepositoryRoot -Label 'Repository asset path'

if (-not (Test-Path -LiteralPath $source -PathType Container)) {
    throw "Modding Kit asset directory was not found: $source"
}

$assets = @(
    Get-ChildItem -LiteralPath $source -File |
        Where-Object { $_.Extension -in @('.uasset', '.umap') } |
        Sort-Object Name
)
if ($assets.Count -eq 0) {
    throw "No .uasset or .umap files were found in: $source"
}

New-Item -ItemType Directory -Path $target -Force | Out-Null

$manifestAssets = foreach ($asset in $assets) {
    $destination = Join-Path $target $asset.Name
    Copy-Item -LiteralPath $asset.FullName -Destination $destination -Force
    $copied = Get-Item -LiteralPath $destination
    $hash = Get-FileHash -LiteralPath $destination -Algorithm SHA256
    [ordered]@{
        path = ('Content/Mods/BreedingPlanner/' + $asset.Name)
        bytes = $copied.Length
        sha256 = $hash.Hash.ToLowerInvariant()
    }
}

$manifest = [ordered]@{
    schema_version = 1
    asset_root = 'Content/Mods/BreedingPlanner'
    asset_count = $manifestAssets.Count
    assets = @($manifestAssets)
}
$manifestPath = Join-Path $RepositoryRoot 'unreal\asset-manifest.json'
$manifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $manifestPath -Encoding UTF8

Write-Output "Copied $($assets.Count) project-owned Unreal assets."
Write-Output "Source: $source"
Write-Output "Target: $target"
Write-Output "Manifest: $manifestPath"
$manifestAssets | Format-Table path, bytes, sha256 -AutoSize
