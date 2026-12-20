# CoreMiner Agent for Microsoft 365 Copilot (Prioridade P0)

> **Status de validação:** **Pendente de validação em tenant Microsoft 365 corporativo autorizado** (manifestos e arquitetura prontos conforme Microsoft Learn 2026; nenhum serviço Azure/M365 foi contratado nem publicado em marketplace).

## Por Que Este Caminho Foi Escolhido (`ADR-003`)
- Skills `SKILL.md` com scripts Python locais **não** executam `coreminer` no M365 Copilot (sandbox `CodeInterpreter` sem rede e sem `pip`, e M365 Copilot não aceita MCP `stdio`).
- **Fase 1 (MVP recomendado):** **Declarative Agent** (`manifest.json` + `declarativeAgent.json` + `ai-plugin.json`) conectado via **HTTPS (`Streamable HTTP` `/mcp` ou OpenAPI 3.1)** ao backend corporativo CoreMiner em **Azure Container Apps** protegido por **Microsoft Entra ID (OAuth 2.0 / OBO)** e distribuído via **M365 Admin Center → Integrated Apps**.
- **Licenciamento:** exige licença **Microsoft 365 Copilot (\$30/usuário/mês)**; **não** aciona Power Platform Premium nem cobrança variável de Copilot Credits.

## Pré-Requisitos Obrigatórios Antes do Deploy em Produção
1. `COREMINER_DISABLE_USER_MODELS=1` (kill-switch ativo — bloqueia `exec()`).
2. App Registration no Microsoft Entra ID com OAuth 2.0 / OBO + RBAC por unidade/mina + TLS 1.3 + auditoria SIEM sem logar teores/massas sensíveis.
3. Fechamento da trilha de licenciamento (`docs/licensing/RELEASE-GATES.md` — Licença Comercial + CLA antes de oferta comercial B2B).
4. Conformidade com **Microsoft Purview** (respeitar rótulos de sensibilidade e permissões do usuário em Teams/SharePoint/OneDrive; zero indexação indiscriminada).

## Arquivos deste Pacote
- `declarativeAgent.json`: definição do agente declarativo CoreMiner (instruções `< 8.000` chars + referência ao plugin).
- `ai-plugin.json`: manifesto do API Plugin v2.4 apontando para `web/openapi.json` / endpoint MCP remoto.
- Substituir placeholders `<COREMINER_HTTPS_BASE_URL>` e `<ENTRA_OAUTH_VAULT_ID>` durante a implantação no tenant do cliente.
