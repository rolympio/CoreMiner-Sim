# ADR-002 — Governança Multi-Agente com GitHub Primário e Google Drive Complementar

- **Identificador:** `ADR-002`
- **Data:** 2026-12-20
- **Status:** Aceito (em verificação pelo teste real de comunicação)
- **Responsável:** Google Antigravity (conforme diretriz de Ricardo Olympio de Freitas)
- **Issue:** #52 (`CONS-2026-12-20-001`, https://github.com/rolympio/CoreMiner-Sim/issues/52)
- **Pull Request:** #51 (https://github.com/rolympio/CoreMiner-Sim/pull/51)
- **Commit:** `37133f8` (baseline `6469e75`)

## Contexto

O projeto CoreMiner-Sim passou a operar com múltiplos agentes especializados: **Google Antigravity** (coordenação de desenvolvimento), **ChatGPT** (consultor e auditor independente) e **Muse** (coordenação editorial e audiovisual), sob autoridade final de **Ricardo Olympio de Freitas**. O Muse já opera protocolo aprovado no Google Drive (`1dUP7encbm3pKJLI0qYwxzdhqVID_BMU5`, 8 pastas).

## Alternativas Consideradas

1. **Centralizar toda comunicação técnica apenas no Google Drive:** rejeitada — desacopla revisões de código dos commits, diffs, CI e histórico Git.
2. **Substituir o Google Drive pelo GitHub para mídia e relatórios extensos:** rejeitada — comprometeria o fluxo audiovisual já operacional do Muse e violaria a diretriz de preservar as 8 pastas existentes.
3. **Modelo Dual Integrado: GitHub como fonte técnica primária + Google Drive como canal complementar preservado (Escolhida).**

## Decisão

1. Adotar o **GitHub (`rolympio/CoreMiner-Sim`)** como fonte primária de verdade técnica (16 labels oficiais, issues `[CONSULTORIA]`, PRs com evidências, Gates 0–7, `docs/governance/`, `docs/adr/` e `state/processed_messages.json`).
2. Preservar integralmente as 8 pastas do Google Drive (`1dUP7encbm3pKJLI0qYwxzdhqVID_BMU5`) e `PROTOCOLO-COMUNICACAO-DRIVE.md` para operação do Muse, relatórios extensos, vídeos e identidade visual (`CoreMiner-identidade-oficial.png`), com referência cruzada a issues/commits do GitHub.
3. Manter a comunicação com o ChatGPT em modalidade assíncrona verificável (sem simular respostas e sem contratar APIs pagas sem autorização explícita).

## Fundamentação

- Vincula toda aprovação técnica a um commit SHA verificável e aos resultados de CI.
- Previne loops entre agentes por meio de IDs únicos, controle de remetente e registro de mensagens processadas.
- Evita duplicação documental e preserva investimentos já feitos na trilha editorial/Drive.

## Impactos

- **Positivos:** rastreabilidade completa, separação clara de poderes (sem autoaprovação) e menor sobrecarga operacional sobre o mantenedor.
- **Riscos identificados:** branch `main` atualmente sem proteção no GitHub (`GOV-R01`) e ausência de notificação automática para o ChatGPT (`GOV-R02`), ambos registrados em `RISK_REGISTER.md` com mitigações explícitas.
