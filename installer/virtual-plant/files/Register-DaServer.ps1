<#
.SYNOPSIS  Registra ou remove o servidor OPC DA da Planta Virtual para a MÁQUINA (requer administrador).
#>
param([switch]$Unregister)
$exe = Join-Path $PSScriptRoot 'CoreMiner.OpcDa.exe'
if (-not (Test-Path $exe)) { throw "Não encontrei $exe" }
$arg = if ($Unregister) { '-UnregServer' } else { '-RegServer' }
$p = Start-Process $exe -ArgumentList $arg -Verb RunAs -Wait -PassThru
exit $p.ExitCode
