<#
.SYNOPSIS  Gera o MSI da Planta Virtual (WiX 5.0.2). Requer native/opcda/build.ps1 e build-core-components.ps1 já executados.
.PARAMETER AppDir  (opcional) pasta dist do PyInstaller (CoreMinerSim) a incluir como recurso "aplicativo".
#>
param([string]$Version = '', [string]$AppDir = '')
$ErrorActionPreference = 'Stop'
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
if (-not $Version) { $Version = ((Select-String -Path (Join-Path $root 'pyproject.toml') -Pattern '^version = "(.*)"').Matches[0].Groups[1].Value) }
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw "Versão inválida: $Version" }
$env:PATH += ";$env:USERPROFILE\.dotnet\tools"
$cc = Join-Path $root 'native\opcda\.build\cc-out\wix'
$msm = @{}
foreach ($k in @(@('MsmX64', 'opc-com-proxystub-mergemodule-*-x64.msm'), @('MsmX86', 'opc-com-proxystub-mergemodule-*-x86.msm'),
                 @('SdkMsmX64', 'opc-com-sdk-mergemodule-*-x64.msm'), @('SdkMsmX86', 'opc-com-sdk-mergemodule-*-x86.msm'))) {
  $f = Get-ChildItem $cc -Filter $k[1] | Select-Object -First 1
  if (-not $f) { throw "Merge module ausente ($($k[1])): rode native/opcda/build-core-components.ps1" }
  $msm[$k[0]] = $f.FullName
}
$out = Join-Path $root 'native\opcda\.build\out'
if (-not (Test-Path (Join-Path $out 'CoreMiner.OpcDa.exe'))) { throw 'Rode native/opcda/build.ps1 antes' }
$dist = Join-Path $PSScriptRoot 'out'
New-Item -ItemType Directory -Force $dist | Out-Null
$args2 = @('build', (Join-Path $PSScriptRoot 'CoreMiner.VirtualPlant.wxs'), '-arch', 'x64', '-o', (Join-Path $dist "CoreMiner-VirtualPlant-$Version-x64.msi"),
  '-d', "Version=$Version", '-d', "OpcDaDir=$out", '-d', "ScriptsDir=$(Join-Path $PSScriptRoot 'files')")
foreach ($k in $msm.Keys) { $args2 += @('-d', "$k=$($msm[$k])") }
if ($AppDir) { $args2 += @('-d', "AppDir=$((Resolve-Path $AppDir).Path)") }
& wix @args2
if ($LASTEXITCODE) { throw 'Falha ao gerar o MSI' }
Get-Item (Join-Path $dist "CoreMiner-VirtualPlant-$Version-x64.msi") | ForEach-Object { "$($_.FullName)  $([int]($_.Length/1KB)) KB" }
