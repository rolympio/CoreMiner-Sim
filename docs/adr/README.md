# Architecture Decision Records (ADRs) — CoreMiner-Sim

Esta pasta registra decisões arquiteturais permanentes do **CoreMiner-Sim**. Decisões aceitas são imutáveis; mudanças futuras geram um novo ADR que referencia e substitui (`Superseded by`) o anterior.

## Índice de ADRs

| ID | Título | Data | Status | Referências |
|---|---|---|---|---|
| [ADR-001](./ADR-001-single-official-solver-and-core-first-ai.md) | Preservação do Solver Oficial e Arquitetura *Core-First* para Integração com IA | 2026-12-20 | Proposto (Gate 0 / Gate 1) | `37133f8`, `docs/knowledge/ARCHITECTURE.md` |
| [ADR-002](./ADR-002-multi-agent-governance-github-and-drive.md) | Governança Multi-Agente com GitHub como Fonte Técnica Primária e Google Drive Complementar | 2026-12-20 | Aceito (em verificação) | `docs/governance/GOVERNANCE.md` |
| [ADR-003](./ADR-003-microsoft-365-copilot-hybrid-adapter.md) | Estratégia Híbrida Faseada para Integração com Microsoft 365 Copilot e Excel | 2026-12-20 | Proposto (Gate 1 / Gate 3) | `docs/knowledge/AI_INTEGRATION_READINESS.md` |
| [ADR-004](./ADR-004-virtual-plant-dual-opc.md) | Planta Virtual: simulação quase-estacionária no tempo com OPC UA e OPC DA nativos | 2026-12-24 | Proposto (submetido a revisão e aprovação do mantenedor) | `docs/virtual_plant/` |

## Template Obrigatório de Novo ADR

```markdown
# ADR-NNN — Título Curto e Objetivo

- **Identificador:** ADR-NNN
- **Data:** AAAA-MM-DD
- **Status:** Proposto | Aceito | Substituído por ADR-XXX | Rejeitado
- **Responsável:** Nome / Agente
- **Issue:** #...
- **Pull Request:** #...
- **Commit:** <sha>

## Contexto
## Alternativas Consideradas
## Decisão
## Fundamentação
## Impactos (Positivos, Negativos e Riscos)
```
