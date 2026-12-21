# ADR-003 — Estratégia Híbrida Faseada para Integração com Microsoft 365 Copilot e Excel

- **Identificador:** `ADR-003`
- **Data:** 2026-12-20
- **Status:** Proposto (submetido ao Gate 1 / Gate 3)
- **Responsável:** Google Antigravity (baseado em pesquisa oficial 2026; sujeito à revisão de ChatGPT e aprovação de Ricardo)
- **Issue:** #52 (`CONS-2026-12-20-001`, https://github.com/rolympio/CoreMiner-Sim/issues/52)
- **Pull Request:** #51 (https://github.com/rolympio/CoreMiner-Sim/pull/51)
- **Commit:** `37133f8`

## Contexto

A integração com **Microsoft 365 Copilot** e **Microsoft Excel** é prioritária para adoção corporativa em mineradoras. A pesquisa em documentação oficial Microsoft Learn (2026) comprovou restrições técnicas determinantes:
- Skills `SKILL.md` locais com scripts Python **não** executam `coreminer` no M365 Copilot (scripts não viram tools; `CodeInterpreter` não tem rede nem `pip`);
- M365 Copilot **não suporta MCP `stdio`** (somente remoto `Streamable HTTP` via HTTPS + Entra ID/OAuth ou API Plugin OpenAPI);
- *Python in Excel* bloqueia rede externa; *Office Scripts* `fetch()` falha no Power Automate; *Copilot skills for Excel* está em Preview (não recomendado para produção).

## Alternativas Consideradas

1. **Empacotar `SKILL.md` + scripts Python diretamente no M365 Copilot:** tecnicamente inviável.
2. **Iniciar por Copilot Studio + Custom Connector + On-Prem Data Gateway:** funcional, porém dispara licenciamento **Power Platform Premium** e cobrança variável de Copilot Credits desde o dia 1.
3. **Arquitetura Híbrida Faseada sobre um Único Backend Corporativo (Escolhida):**
   - **Fase 1 (MVP):** Declarative Agent no M365 Copilot + API Plugin OpenAPI / MCP `Streamable HTTP` em Azure Container Apps (Entra ID OBO + Integrated Apps; usa licença M365 Copilot \$30/usuário/mês sem Power Platform Premium).
   - **Fase 2 (Excel):** Excel Task Pane Add-in (`Office.js` + Entra ID NAA/MSAL.js) consumindo a mesma API REST (funciona com M365 padrão sem exigir licença M365 Copilot \$30/mês).
   - **Fase 3 (Opcional):** Copilot Studio + Power Automate apenas quando houver necessidade de PAYG sem licença M365 Copilot, escrita automática em SharePoint/Dataverse ou On-Premises Data Gateway.
   - **Trilha Paralela Confidencial:** MCP `stdio` local + OpenCode/Cline + Ollama/vLLM (*100% air-gapped*).

## Decisão

Adotar a estratégia híbrida faseada sobre um único backend CoreMiner (OpenAPI 3.1 + MCP `Streamable HTTP`), condicionada previamente ao fechamento dos pré-requisitos de segurança (`SEC-R01`, `SEC-R02`, `SEC-R03`) e de licenciamento comercial (`LIC-R01`).

## Fundamentação

Maximiza estabilidade (apenas mecanismos GA), minimiza TCO e licenciamento extra, evita dependência de previews instáveis de Excel e atende simultaneamente clientes cloud M365 e ambientes mineradores *air-gapped*.

## Impactos

- **Positivos:** reutilização integral do backend e do solver oficial; governança corporativa via Entra ID, Integrated Apps e Purview.
- **Negativos / Dependências:** exige hosting HTTPS (Azure Container Apps), App Registration no Entra ID, fila assíncrona para CCDS e fechamento jurídico da Licença Comercial + CLA antes de oferta comercial.
