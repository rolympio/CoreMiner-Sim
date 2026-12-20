---
name: coreminer-uncertainty
description: >-
  Evaluates parametric sensitivity and scenario envelopes around CoreMiner-Sim
  circuits using run_sensitivity_analysis / coreminer sensitivity, while
  honestly disclosing that full Monte Carlo / covariance uncertainty
  propagation is not yet built into the core.
---

# CoreMiner Uncertainty & Sensitivity

## Finalidade e Pré-requisitos
Quantificar o impacto de variações em parâmetros críticos ($d_{50c}$, potência, tempo de residência, $R_w$, $E_p$, taxas cinéticas) sobre $P_{80}$, recuperação, teor e carga circulante usando o solver oficial.
- **Ferramentas:** MCP `run_sensitivity_analysis` ou CLI `coreminer sensitivity`.

## Procedimento
1. Identifique parâmetros com maior incerteza (especialmente os de origem `D` ou `E`).
2. Execute varreduras 1D (`run_sensitivity_analysis`) em faixas fisicamente plausíveis (até 200 pontos por varredura).
3. Apresente tabela comparativa (mínimo, base, máximo), identifique pontos com erro/alerta (`status == "error"` ou `warnings`) e destaque qual variável domina o resultado.

## Limitações Explícitas
- Propagação probabilística multivariada (Monte Carlo / LHS completo sobre o simulador) e matriz de covariância na calibração Plitt ainda **não** existem nativamente no núcleo (planejadas para a Fase 4).
