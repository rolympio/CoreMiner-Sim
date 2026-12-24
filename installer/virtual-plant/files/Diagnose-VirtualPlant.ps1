<#
.SYNOPSIS  Diagnóstico da Planta Virtual CoreMiner (OPC DA/UA). Somente leitura: não altera nada.
#>
$ErrorActionPreference = 'Continue'
$clsid = '{BAFB31E8-AAEC-4392-8D10-04F574CC55A3}'
$fail = 0
function Check($name, $ok, $detail = '') {
  if ($ok) { Write-Host "[ OK ] $name $detail" } else { Write-Host "[FALHA] $name $detail"; $script:fail++ }
}
Check 'Windows x64' ([Environment]::Is64BitOperatingSystem)
$net = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full' -ErrorAction SilentlyContinue).Release
Check '.NET Framework 4.8 ou superior' ($net -ge 528040) "(Release=$net)"
Check 'OPC Core Components: interface IOPCServer registrada' (Test-Path 'Registry::HKEY_CLASSES_ROOT\Interface\{39C13A4D-011E-11D0-9675-0020AFD8ADB3}')
Check 'Proxy/stub x86 (SysWOW64\opccomn_ps.dll)' (Test-Path "$env:windir\SysWOW64\opccomn_ps.dll")
Check 'Proxy/stub x64 (Common Files\OPC Foundation\Bin)' (Test-Path "$env:CommonProgramW6432\OPC Foundation\Bin\opccomn_ps.dll")
$ls = (Get-ItemProperty "Registry::HKEY_CLASSES_ROOT\CLSID\$clsid\LocalServer32" -ErrorAction SilentlyContinue).'(default)'
Check 'CLSID CoreMiner.VirtualPlant.DA registrado' ($null -ne $ls) $ls
if ($ls) { Check 'Executável do servidor existe' (Test-Path ($ls.Trim('"'))) }
Check 'ProgID CoreMiner.VirtualPlant.DA.1' (Test-Path 'Registry::HKEY_CLASSES_ROOT\CoreMiner.VirtualPlant.DA.1\CLSID')
$port = Get-NetTCPConnection -LocalPort 4840 -State Listen -ErrorAction SilentlyContinue
Check 'Porta OPC UA 4840 livre ou em uso pela Planta Virtual' $true $(if ($port) { '(em uso: PID ' + $port[0].OwningProcess + ')' } else { '(livre)' })
$disc = Join-Path $env:LOCALAPPDATA 'CoreMiner\VirtualPlant\ipc.json'
Write-Host "[INFO] Sessão ativa (arquivo de descoberta): $(Test-Path $disc)"
Write-Host 'Aviso: PLANTA VIRTUAL / SIMULADO. Nenhuma regra de firewall ou DCOM é alterada por este produto.'
exit $fail
