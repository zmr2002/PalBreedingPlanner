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
$source = [System.IO.Path]::GetFullPath((Join-Path $RepositoryRoot ('unreal\' + $relativeAssetPath)))
$target = [System.IO.Path]::GetFullPath((Join-Path $ModdingKitRoot $relativeAssetPath))
$manifestPath = Join-Path $RepositoryRoot 'unreal\asset-manifest.json'

function Assert-ChildPath {
    param([string]$Child, [string]$Parent, [string]$Label)
    $parentWithSeparator = $Parent.TrimEnd('\') + '\'
    if (-not $Child.StartsWith($parentWithSeparator, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "$Label is outside the allowed root: $Child"
    }
}

Assert-ChildPath -Child $source -Parent $RepositoryRoot -Label 'Repository asset path'
Assert-ChildPath -Child $target -Parent $ModdingKitRoot -Label 'Modding Kit asset path'

if (-not (Test-Path -LiteralPath $source -PathType Container)) {
    throw "Repository asset mirror was not found: $source"
}
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    throw "Asset manifest was not found: $manifestPath"
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$assets = @($manifest.assets)
if ($manifest.asset_root -ne 'Content/Mods/BreedingPlanner' -or $assets.Count -eq 0) {
    throw 'Asset manifest has an unexpected root or contains no assets.'
}

New-Item -ItemType Directory -Path $target -Force | Out-Null

foreach ($asset in $assets) {
    $name = [System.IO.Path]::GetFileName([string]$asset.path)
    $sourceFile = Join-Path $source $name
    $targetFile = Join-Path $target $name
    if (-not (Test-Path -LiteralPath $sourceFile -PathType Leaf)) {
        throw "Manifest asset is missing from the repository mirror: $sourceFile"
    }
    $sourceHash = (Get-FileHash -LiteralPath $sourceFile -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($sourceHash -ne [string]$asset.sha256) {
        throw "Repository asset does not match the manifest: $name"
    }
    Copy-Item -LiteralPath $sourceFile -Destination $targetFile -Force
    $targetHash = (Get-FileHash -LiteralPath $targetFile -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($targetHash -ne $sourceHash) {
        throw "Copied Modding Kit asset failed hash verification: $name"
    }
    Write-Output "Copied: $name ($targetHash)"
}

Write-Output "Restored $($assets.Count) project-owned Unreal assets."
Write-Output "Source: $source"
Write-Output "Target: $target"
