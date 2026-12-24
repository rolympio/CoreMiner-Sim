<#
.SYNOPSIS  Registra/remove o servidor OPC DA da Planta Virtual para o USUÁRIO ATUAL (HKCU), sem admin.
.NOTES     Pré-requisito: OPC Core Components (proxy/stub) já instalados na máquina.
           Registro de máquina inteira: CoreMiner.OpcDa.exe -RegServer (requer admin).
#>
param([Parameter(Mandatory)][string]$Exe, [switch]$Unregister)
$ErrorActionPreference = 'Stop'
$clsid = '{BAFB31E8-AAEC-4392-8D10-04F574CC55A3}'
$progId = 'CoreMiner.VirtualPlant.DA.1'
$verInd = 'CoreMiner.VirtualPlant.DA'
$desc = 'CoreMiner Virtual Plant OPC DA Server (PLANTA VIRTUAL / SIMULADO)'
$cls = 'HKCU:\Software\Classes'
if ($Unregister) {
  foreach ($k in "$cls\CLSID\$clsid", "$cls\$progId", "$cls\$verInd") { Remove-Item $k -Recurse -Force -ErrorAction SilentlyContinue }
  Write-Host 'Registro por usuário removido'; return
}
$Exe = (Resolve-Path $Exe).Path
New-Item "$cls\CLSID\$clsid" -Force -Value $desc | Out-Null
New-Item "$cls\CLSID\$clsid\LocalServer32" -Force -Value "`"$Exe`"" | Out-Null
New-Item "$cls\CLSID\$clsid\ProgID" -Force -Value $progId | Out-Null
New-Item "$cls\CLSID\$clsid\VersionIndependentProgID" -Force -Value $verInd | Out-Null
New-Item "$cls\CLSID\$clsid\OPC" -Force | Out-Null
New-Item "$cls\CLSID\$clsid\OPC\Vendor" -Force -Value 'CoreMiner' | Out-Null
# categorias OPC DA 2.0 e 3.0 (descoberta por enumeradores)
foreach ($cat in '{63D5F432-CFE4-11D1-B2C8-0060083BA1FB}', '{CC603642-66D7-48F1-B69A-B625E73652D7}') {
  New-Item "$cls\CLSID\$clsid\Implemented Categories\$cat" -Force | Out-Null
}
New-Item "$cls\$progId" -Force -Value $desc | Out-Null
New-Item "$cls\$progId\CLSID" -Force -Value $clsid | Out-Null
New-Item "$cls\$verInd" -Force -Value $desc | Out-Null
New-Item "$cls\$verInd\CLSID" -Force -Value $clsid | Out-Null
New-Item "$cls\$verInd\CurVer" -Force -Value $progId | Out-Null
Write-Host "Registrado para o usuário atual: $progId -> $Exe"
