<#
.SYNOPSIS  Teste de instalação do MSI: instala, valida o registro COM (HKLM), roda a sessão DA com o cliente
           independente, desinstala e confirma o rollback. Requer administrador. Sai com código != 0 em falha.
#>
param([Parameter(Mandatory)][string]$Msi, [string]$Client = '')
$ErrorActionPreference = 'Stop'
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$clsid = '{BAFB31E8-AAEC-4392-8D10-04F574CC55A3}'
$tmp = if ($env:RUNNER_TEMP) { $env:RUNNER_TEMP } else { $env:TEMP }
$log = Join-Path $tmp 'coreminer-vp-install.log'
function Assert($ok, $msg) { if (-not $ok) { throw "FALHA: $msg" } else { Write-Host "OK: $msg" } }

Assert (-not (Test-Path "Registry::HKEY_CLASSES_ROOT\CLSID\$clsid")) 'sem registro COM antes da instalação'
$p = Start-Process msiexec -ArgumentList '/i', "`"$Msi`"", '/qn', '/norestart', '/l*v', "`"$log`"" -Wait -PassThru
Assert ($p.ExitCode -eq 0) "msiexec /i retornou $($p.ExitCode) (log: $log)"
$exe = Join-Path $env:ProgramFiles 'CoreMiner\opcda\CoreMiner.OpcDa.exe'
Assert (Test-Path $exe) 'servidor DA instalado'
$ls = (Get-ItemProperty "Registry::HKEY_CLASSES_ROOT\CLSID\$clsid\LocalServer32").'(default)'
Assert ($ls.Trim('"') -eq $exe) "LocalServer32 aponta para o executável instalado ($ls)"
Assert (Test-Path 'Registry::HKEY_CLASSES_ROOT\CoreMiner.VirtualPlant.DA.1\CLSID') 'ProgID registrado'
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $env:ProgramFiles 'CoreMiner\opcda\Diagnose-VirtualPlant.ps1')
Assert ($LASTEXITCODE -eq 0) 'diagnóstico sem falhas'

if ($Client) {
  $env:COREMINER_DA_EXE = $exe
  $session = Start-Process uv -ArgumentList 'run', 'python', '-m', 'coreminer.virtual_plant', '--protocol', 'da', '--noise', '0' -PassThru -WorkingDirectory $root -RedirectStandardOutput (Join-Path $tmp 'vp-session.out') -RedirectStandardError (Join-Path $tmp 'vp-session.err')
  try {
    $deadline = (Get-Date).AddSeconds(90)
    $ready = $false
    while ((Get-Date) -lt $deadline -and -not $ready) { Start-Sleep 1; $ready = (Select-String -Path (Join-Path $tmp 'vp-session.out') -Pattern 'READY' -Quiet -ErrorAction SilentlyContinue) }
    Assert $ready 'sessão da planta virtual ficou pronta'
    $out = & $Client scenario
    Assert ($LASTEXITCODE -eq 0) "cliente DA retornou $LASTEXITCODE"
    $out | ForEach-Object { Write-Host $_ }
    Assert (-not ($out -match 'FAIL')) 'cenário DA do cliente independente sem falhas (instalação via MSI)'
  } finally { Stop-Process -Id $session.Id -Force -ErrorAction SilentlyContinue; Get-Process CoreMiner.OpcDa -ErrorAction SilentlyContinue | Stop-Process -Force }
}

$p = Start-Process msiexec -ArgumentList '/x', "`"$Msi`"", '/qn', '/norestart', '/l*v', "`"$log.uninstall`"" -Wait -PassThru
Assert ($p.ExitCode -eq 0) "msiexec /x retornou $($p.ExitCode)"
Assert (-not (Test-Path "Registry::HKEY_CLASSES_ROOT\CLSID\$clsid")) 'rollback: CLSID removido'
Assert (-not (Test-Path "Registry::HKEY_CLASSES_ROOT\CoreMiner.VirtualPlant.DA.1")) 'rollback: ProgID removido'
Assert (-not (Test-Path $exe)) 'rollback: arquivos removidos'
Write-Host 'INSTALADOR: todas as verificações passaram'
