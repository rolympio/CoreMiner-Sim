# Planta Virtual — evidência de verificação

> PLANTA VIRTUAL / SIMULADO — dinâmica quase-estacionária (classe D). **Não validado com dados industriais reais.**
> A revisão por subagente é auditoria automatizada, não aprovação do mantenedor nem de consultor.

## Marcos (branch `feature/virtual-plant`, PR #71 rascunho)

| Marco | Commit | Evidência |
|---|---|---|
| M1 motor/tags | f6d1ef8 | `tests/test_virtual_plant_engine.py` |
| M2 OPC UA | 8229a9d, 258d5b3 | asyncua (4 cenários) + node-opcua 11/11 (`evidence/ua-node-opcua.txt`) |
| M3/M4 OPC DA nativo (COM) | 961c24f | cliente RCW independente 15/15 em x64 e x86; `tests/test_virtual_plant_da.py` |
| API/UI | ba03801, 0bd9de7 | vitest 73 passaram; lint/tsc/build OK |
| Instalador MSI | 3c1d1a6 | `evidence/installer-test.txt` (instala, diagnostica, 15/15, desinstala) |
| CI | b94a403…a5dd97f | run 51689963126: 6/6 checks verdes |

## Verificação final local (2026-12-25)

- `ruff check`, `ruff format --check`, `mypy` (172 arquivos): limpos.
- Suíte completa: **764 passaram, 5 falharam, 10 desmarcados (lentos)**, 94% de cobertura, 1017 s.
  As 5 falhas são todas de UA/sessão com *timeout* (a máquina estava sob carga/pós-suspensão; a mesma suíte levou 367 s antes).
  Reexecutadas isoladamente: `test_virtual_plant_{da,session,ua}.py` → **15 passaram** (94 s). Não houve alteração de código entre as duas execuções; a causa (carga do host) é inferência, não foi provada.

## Soak (UA + DA simultâneos) — **NÃO atingiu o critério**

Alvo: 135 min. `evidence/soak-ua-da-run1-FALHOU-suspensao.json` mostra 155 amostras, `wall_s`=36 538 (a máquina suspendeu; o relógio monotônico não conta o sono), 27 overruns, 89 amostras ruins.
- Aos ~36 min de relógio houve um passo de 10,7 s; o servidor DA saiu pelo desligamento por perda de IPC (>3 s, comportamento projetado) e a sessão passou a reportar `da: failed`, **sem reinício automático**. UA permaneceu `ready` até o fim, com leituras de 0,6–17 ms.
- Leituras DA seguintes vieram de nova ativação COM do próprio cliente do teste, não da sessão; não contam como estabilidade do DA.
- `python_mb` mede o primeiro python.exe (inexato).
- Conclusão: **não há evidência de 2 h de operação contínua do DA.** Pendente: repetir o soak sem suspensão do host e decidir (Ricardo) se a sessão deve reiniciar o DA automaticamente.

## Limites e riscos

DCOM herda padrões da máquina (restrição local falhou com 0x80070551); binários sem assinatura; SDK Softing em fim de vida (2022); sem teste de DCOM remoto/LAN; UaExpert/clientes comerciais não testados; sem inventário (balanço dinâmico exige novo Gate); API interna do asyncua (`AttributeService`). Fechamento de massa = resíduo do solver (<1e-5 t/h).

## Reversão

Descartar a branch/PR #71; desinstalar o MSI (remove CLSID/ProgID e arquivos). Nada foi mergeado.
