@echo off
rem Retoma o desenvolvimento da Planta Virtual (checkpoint 2026-12-25).
rem   retomar-planta-virtual.bat          -> sessao nova no worktree, com prompt de retomada
rem   retomar-planta-virtual.bat sessao   -> continua a conversa original (mesmo contexto)
setlocal
set "PROMPT=Responda em portugues do Brasil. Retome a Planta Virtual OPC do checkpoint: leia C:\Users\rolym\.claude\projects\D--Repos-CoreMiner-Sim\memory\virtual-plant-opc-state.md e docs\virtual_plant\EVIDENCE.md. Siga a lista 'Pendente ao retomar' (conferir soak, re-registrar COM HKCU, suite completa, atualizar EVIDENCE.md e PR #71). Nao faca merge nem release; decisoes do Ricardo ficam para ele."
if /i "%~1"=="sessao" (
  cd /d D:\Repos\CoreMiner-Sim
  claude --resume 6ccab60a-43a9-48f0-852b-6139d8bba119
) else (
  cd /d D:\Repos\CoreMiner-Sim-vplant
  claude "%PROMPT%"
)
endlocal
