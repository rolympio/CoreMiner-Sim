<#
.SYNOPSIS  Compila os OPC Core Components (MIT) do fonte pinado e gera os merge modules usados pelo instalador.
.NOTES     Requer VS (C++ desktop, toolset v143), CMake e WiX 5.0.2 (dotnet tool install --global wix --version 5.0.2).
           WiX 7 NÃO deve ser usado (exige aceitar o EULA OSMF). Binários resultantes NÃO são assinados.
#>
$ErrorActionPreference = 'Stop'
$b = Join-Path $PSScriptRoot '.build'
$sha = 'efe0d1d1ea86a8a727bf26a501a261765e836766'
$cc = Join-Path $b 'corecomponents'
New-Item -ItemType Directory -Force $b | Out-Null
if (-not (Test-Path $cc)) { git clone https://github.com/OPCF-Members/OPC-Classic-CoreComponents $cc }
git -C $cc checkout --quiet $sha
if ((git -C $cc rev-parse HEAD) -ne $sha) { throw "Core Components fora do commit pinado $sha" }
$vs = & (Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe') -latest -products * -property installationPath
$cmake = Get-ChildItem $vs -Recurse -Filter cmake.exe -ErrorAction SilentlyContinue | Select-Object -First 1
if ($cmake) { $env:PATH += ";$($cmake.DirectoryName)" }
$env:PATH += ";$env:USERPROFILE\.dotnet\tools"
if ((wix --version) -notlike '5.0.*') { throw 'Use WiX 5.0.x (dotnet tool install --global wix --version 5.0.2)' }
& (Join-Path $cc 'build.ps1') -SkipTests -OutDir (Join-Path $b 'cc-out')
if ($LASTEXITCODE) { throw 'Falha ao compilar os Core Components' }
Get-ChildItem (Join-Path $b 'cc-out\wix') -Filter *.msm | ForEach-Object { $_.FullName }
