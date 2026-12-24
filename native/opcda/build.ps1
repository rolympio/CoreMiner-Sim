<#
.SYNOPSIS
  Compila o servidor OPC DA nativo (CoreMiner.OpcDa.exe) a partir de fontes pinadas.
.DESCRIPTION
  1. Clona o Softing OPC Classic SDK (MIT) no commit pinado e compila o núcleo nativo OTBux64.dll
     (x64, Unicode) com CRT estático (/MT) para não exigir redistribuível VC++.
  2. Gera e compila o wrapper .NET (net48) a partir da lista oficial de fontes do SDK.
  3. Compila CoreMiner.OpcDa.exe. Saída: native/opcda/.build/out (não versionada).
  Requer: VS 2022/2026 com "Desktop development with C++" + ATL, .NET SDK. Não instala nada.
#>
param(
  [string]$Toolset = '',
  [string]$SdkSha = '08f4b3e968acfce4b775299741cef1819e24fda1'
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$b = Join-Path $root '.build'
$out = Join-Path $b 'out'
New-Item -ItemType Directory -Force $b, $out | Out-Null

$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Workload.NativeDesktop -property installationPath
if (-not $vs) { throw 'Visual Studio com a carga C++ desktop não encontrado' }
$msbuild = Join-Path $vs 'MSBuild\Current\Bin\amd64\MSBuild.exe'
if (-not $Toolset) {
  $Toolset = if (Test-Path (Join-Path $vs 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.v143.default.txt')) { 'v143' } else { 'v145' }
}
Write-Host "Toolset: $Toolset"

$sdk = Join-Path $b 'sdk'
if (-not (Test-Path $sdk)) {
  git clone -c core.longpaths=true https://github.com/SoftingIndustrial/OPC-Classic-SDK $sdk
  git -C $sdk config core.longpaths true
}
git -C $sdk checkout --quiet $SdkSha
git -C $sdk restore --source=HEAD --staged --worktree :/ 2>$null
if ((git -C $sdk rev-parse HEAD) -ne $SdkSha) { throw "SDK não está no commit pinado $SdkSha" }
$dev = Join-Path $sdk 'development'

# 1) núcleo nativo (cópia de trabalho: CRT estático)
$vcx = Join-Path $dev 'core\src\OTB\OTB_VS2019.vcxproj'
(Get-Content $vcx -Raw) -replace 'MultiThreadedDebugDLL', 'MultiThreadedDebug' -replace 'MultiThreadedDLL', 'MultiThreaded' | Set-Content $vcx
& $msbuild $vcx -p:Configuration=ReleaseU -p:Platform=x64 "-p:PlatformToolset=$Toolset" -v:minimal -nologo
if ($LASTEXITCODE) { throw 'Falha ao compilar OTBux64.dll' }
Copy-Item (Join-Path $dev 'bin\OTBux64.dll') $out -Force

# 2) wrapper .NET: lista de compilação oficial do SDK
$src = Join-Path $dev 'NET\src'
$files = ([xml](Get-Content (Join-Path $src 'OPCToolboxNET_VS2019.csproj'))).Project.ItemGroup.Compile |
  Where-Object { $_.Include } | ForEach-Object { "    <Compile Include=`"$src\$($_.Include)`" />" }
$wrapper = Join-Path $b 'wrapper'
New-Item -ItemType Directory -Force $wrapper | Out-Null
@"
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net48</TargetFramework><AssemblyName>OPCToolboxNET</AssemblyName>
    <AllowUnsafeBlocks>true</AllowUnsafeBlocks><GenerateAssemblyInfo>false</GenerateAssemblyInfo>
    <EnableDefaultCompileItems>false</EnableDefaultCompileItems><LangVersion>latest</LangVersion>
    <DefineConstants>TRACE;NDEBUG;NET461</DefineConstants>
    <NoWarn>`$(NoWarn);CS1591;CS0618;CS0649;CS0169;CS0414</NoWarn>
  </PropertyGroup>
  <ItemGroup>
$($files -join "`n")
    <Reference Include="System.Windows.Forms" /><Reference Include="System.Drawing" /><Reference Include="System.Xml.Linq" />
    <PackageReference Include="Microsoft.NETFramework.ReferenceAssemblies" Version="1.0.3" PrivateAssets="all" />
  </ItemGroup>
</Project>
"@ | Set-Content (Join-Path $wrapper 'OPCToolboxNET.csproj')
dotnet build (Join-Path $wrapper 'OPCToolboxNET.csproj') -c Release -nologo -o $out
if ($LASTEXITCODE) { throw 'Falha ao compilar OPCToolboxNET.dll' }

# 3) servidor CoreMiner.OpcDa
dotnet build (Join-Path $root 'CoreMiner.OpcDa\CoreMiner.OpcDa.csproj') -c Release -nologo "-p:ToolboxDir=$out" -o $out
if ($LASTEXITCODE) { throw 'Falha ao compilar CoreMiner.OpcDa.exe' }
# 4) cliente DA independente (RCWs da OPC Foundation, MIT) em x64 e x86
$ccSha = 'efe0d1d1ea86a8a727bf26a501a261765e836766'
$cc = Join-Path $b 'corecomponents'
if (-not (Test-Path $cc)) { git clone https://github.com/OPCF-Members/OPC-Classic-CoreComponents $cc }
git -C $cc checkout --quiet $ccSha
if ((git -C $cc rev-parse HEAD) -ne $ccSha) { throw "Core Components fora do commit pinado $ccSha" }
foreach ($bits in 'x64', 'x86') {
  $dest = Join-Path $b "client-$bits"
  dotnet build (Join-Path $root 'CoreMiner.OpcDa.TestClient\CoreMiner.OpcDa.TestClient.csproj') -c Release -nologo "-p:Bitness=$bits" -o $dest
  if ($LASTEXITCODE) { throw "Falha ao compilar o cliente DA $bits" }
}
Write-Host "OK: $out\CoreMiner.OpcDa.exe"
Get-ChildItem $out -Name
