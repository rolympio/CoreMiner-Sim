# Modelo — Planta Virtual quase-estacionária (classe D)

**Status:** experimental, **não validado com dados industriais reais**. Hipóteses classe **D**; avisos D/E do solver
são propagados para a UI. Nenhuma equação do solver oficial foi alterada (`Equipment.version` intacta).

## Formulação

Para cada atuador (alimentação de sólidos, água, parâmetros operacionais mapeados):

`ACT(t+Δt) = SP + (ACT(t) − SP) · exp(−Δt/τ_a)`  (SP constante no passo; `τ_a = 0` ⇒ instantâneo)

O `Project` efetivo (alimentações escaladas por `ACT/valor inicial`; parâmetros substituídos) é resolvido
por `coreminer.project.simulate` — **o estado físico `.TRUE` é a solução estacionária do solver oficial** para as entradas
efetivas daquele instante. Instrumentos (`.PV`):

`PV_f(t+Δt) = TRUE + (PV_f(t) − TRUE)·exp(−Δt/τ_s)`;  `PV = PV_f + N(0, σ_rel·|TRUE₀|) + bias + deriva·t`
(quantização/atraso de transporte e *stuck/dropout* disponíveis; *dropout* ⇒ qualidade Bad, nunca Good fictício).
O ruído instrumental **nunca** entra no balanço físico. A perturbação de alimentação é separada (`disturbance_relative`) e
aplicada ao alvo do atuador antes do solver (conserva o balanço do solver).

## O que **não** é

Não há estoque (hold-up) nem transporte: a resposta física é a do atuador filtrado passando por um solver estacionário.
Não é um simulador dinâmico de inventário de moinho/caixa/ciclone. Esta camada é uma **aproximação quase-estacionária
rotulada** (classe D).

## Fechamento de massa

Estado atual: o fechamento é o `Simulation.Residual_tph` do solver (teste: `< 1e-5` t/h em todos os passos de uma resposta a degrau).
Em regime permanente reproduz exatamente o solver oficial (teste de equivalência nos três exemplos oficiais).

## Próximo Gate (exige aprovação — matriz de autoridade "Alteração de equações": **E**)

Camada de estados físicos por equipamento: `dM/dt = Σentradas − Σsaídas` por espécie/faixa granulométrica, leis de
descarga a partir do estoque, atraso de transporte; em regime reproduz o solver oficial; positividade e fechamento integrado
`entrada − saída − ΔM`. Interface extensível prevista: estado por equipamento + passo integrador explícito/implícito com
verificação de convergência de passo. Parâmetros devem vir de referência verificada em `docs/models/`.
