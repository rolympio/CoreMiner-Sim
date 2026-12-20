---
description: Regras de integridade científica, equações, origens A-E e honestidade de validação no CoreMiner-Sim.
---

# Regra 01 — Integridade Científica

1. **Nunca inventar resultados:** todo número de balanço de massa, $P_{80}$, recuperação, teor, pressão, potência ou convergência deve vir da execução real do núcleo `coreminer`.
2. **Equações protegidas:** não alterar equações em `src/coreminer/equipments/`, `calibration.py` ou `design/` sem referência bibliográfica verificada em `docs/models/`, justificativa explícita, teste independente e incremento de `Equipment.version`.
3. **Zero hipóteses silenciosas:** qualquer valor assumido (cinética, carga circulante, $W_i$, $R_w$, geometria) deve declarar origem (`A` medido, `B` comparável, `C` literatura, `D` hipótese, `E` desconhecido) e emitir aviso quando `D` ou `E`.
4. **Verificação ≠ Validação em planta:** o CoreMiner-Sim **não é validado com dados industriais reais**. Nunca descrever testes de CI ou benchmarks do Cap. 10 de King como validação industrial; preservar o aviso em relatórios, APIs, MCP e respostas de agentes.
5. **Não atribuir capacidades inexistentes:** liberação mineral 3D, química reativa, balanço térmico/gases, queima de pelotas, reologia não-newtoniana, reconciliação BILCO, simulação dinâmica e OPC UA **não existem** no software atual.
