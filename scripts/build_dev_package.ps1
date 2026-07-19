[CmdletBinding()]
param(
    [string]$RepositoryRoot,
    [string]$OutputRoot,
    [string]$LogicModPath
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($RepositoryRoot)) {
    $RepositoryRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
}
if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
    $OutputRoot = Join-Path $RepositoryRoot 'local\dev-package'
}
if ([string]::IsNullOrWhiteSpace($LogicModPath)) {
    $LogicModPath = Join-Path $RepositoryRoot 'build\ue-package\Windows\Pal\Content\Paks\pakchunk1-Windows.pak'
}

$RepositoryRoot = [System.IO.Path]::GetFullPath($RepositoryRoot)
$OutputRoot = [System.IO.Path]::GetFullPath($OutputRoot)
$LogicModPath = [System.IO.Path]::GetFullPath($LogicModPath)
$packageRoot = Join-Path $OutputRoot 'BreedingPlanner'
$scriptsRoot = Join-Path $packageRoot 'Scripts'
$generatedManifestPath = Join-Path $RepositoryRoot 'generated\lua\breeding_data.manifest.json'

function Assert-File {
    param([string]$Path, [string]$Label)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "$Label was not found: $Path"
    }
}

Assert-File -Path $generatedManifestPath -Label 'Generated data manifest'
$generatedManifest = Get-Content -LiteralPath $generatedManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$generatedDataPath = Join-Path $RepositoryRoot 'generated\lua\breeding_data.lua'
Assert-File -Path $generatedDataPath -Label 'Generated Lua data'
Assert-File -Path $LogicModPath -Label 'Cooked LogicMod pak'
$generatedHash = (Get-FileHash -LiteralPath $generatedDataPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($generatedHash -ne [string]$generatedManifest.output_sha256) {
    throw 'breeding_data.lua does not match its generated manifest. Run the generator first.'
}

$sourceFiles = [ordered]@{
    'Info.json' = Join-Path $RepositoryRoot 'workshop\Info.template.json'
    'Scripts/main.lua' = Join-Path $RepositoryRoot 'src\lua\main.lua'
    'Scripts/breeding_query.lua' = Join-Path $RepositoryRoot 'src\lua\breeding_query.lua'
    'Scripts/breeding_data.lua' = $generatedDataPath
    'LogicMods/BreedingPlanner.pak' = $LogicModPath
}
foreach ($entry in $sourceFiles.GetEnumerator()) {
    Assert-File -Path $entry.Value -Label $entry.Key
}

New-Item -ItemType Directory -Path $scriptsRoot -Force | Out-Null
$fileRecords = foreach ($entry in $sourceFiles.GetEnumerator()) {
    $relativePath = $entry.Key.Replace('/', '\')
    $destination = Join-Path $packageRoot $relativePath
    $destinationParent = Split-Path -Parent $destination
    New-Item -ItemType Directory -Path $destinationParent -Force | Out-Null
    Copy-Item -LiteralPath $entry.Value -Destination $destination -Force
    $copied = Get-Item -LiteralPath $destination
    [ordered]@{
        path = $entry.Key
        bytes = $copied.Length
        sha256 = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant()
    }
}

$allowedPaths = @($sourceFiles.Keys) + @('build-manifest.json')
$unexpected = @(
    Get-ChildItem -LiteralPath $packageRoot -Recurse -File |
        ForEach-Object {
            $_.FullName.Substring($packageRoot.Length + 1).Replace('\', '/')
        } |
        Where-Object { $_ -notin $allowedPaths }
)
if ($unexpected.Count -gt 0) {
    throw "Development package contains unexpected files: $($unexpected -join ', ')"
}

$buildManifest = [ordered]@{
    schema_version = 1
    package_name = 'BreedingPlanner'
    version = '0.1.0-dev'
    game_version = [string]$generatedManifest.game_version
    steam_build_id = [string]$generatedManifest.steam_build_id
    logic_mod_included = $true
    files = @($fileRecords)
}
$buildManifestPath = Join-Path $packageRoot 'build-manifest.json'
$buildManifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $buildManifestPath -Encoding UTF8

Write-Output "Development package prepared: $packageRoot"
Write-Output 'LogicMod included: true'
$fileRecords | ForEach-Object {
    Write-Output ("{0} | {1} bytes | {2}" -f $_.path, $_.bytes, $_.sha256)
}
