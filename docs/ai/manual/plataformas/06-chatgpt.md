# 6. ChatGPT (OpenAI Web & Apps)

> **Status real na `v0.4.0`:**
> - **Uso local assistido por CLI / arquivos JSON e `.xlsx`:** disponível hoje (sem expor sua máquina na internet).
> - **Conector MCP remoto (`POST /mcp`) ou Custom GPT via OpenAPI:** **bloqueado até a implementação de OAuth 2.1 / HTTPS corporativo (Gate 3 / `SEC-R01`)**. Nunca exponha `localhost:8000` diretamente via túnel público sem autenticação.

---

## 6.1 Como baixar e preparar o fluxo seguro hoje (custo adicional `\$0`)

1. Instale o CoreMiner-Sim `v0.4.0` localmente (`CoreMinerSim-Setup-0.4.0.exe` ou `uv sync --locked`).
2. O ChatGPT **não** executa `coreminer mcp` via `stdio` diretamente na versão web. Por isso, o fluxo seguro hoje combina:
   - **ChatGPT** para estruturar hipóteses, interpretar relatórios públicos/sintéticos e montar o JSON de projeto ou o comando `coreminer`;
   - **Seu computador (CoreMiner-Sim)** para executar o solver oficial e gerar o resultado JSON/`.xlsx`.

---

## 6.2 Como chamar e usar (fluxo seguro em 3 passos)

### Passo 1 — Peça ao ChatGPT para organizar o mapeamento ou gerar o comando CLI
> *"Tenho uma planilha granulométrica sintética com malhas em mm na coluna C (linhas 11 a 15) e passante acumulado (%) na coluna D. Monte o comando exato `uv run coreminer validate` sem inventar a pressão de alimentação ausente."*

### Passo 2 — Execute localmente no CoreMiner-Sim oficial
```powershell
uv run --no-sync coreminer simulate projeto.json --json > resultado.json
uv run --no-sync coreminer export projeto.json --out resultado.xlsx
uv run --no-sync coreminer report projeto.json --out relatorio.md
```

### Passo 3 — *(Opcional, apenas com dados não confidenciais)* Peça revisão crítica ao ChatGPT
Envie o `relatorio.md` ou `resultado.json` (gerados pelo solver oficial) para o ChatGPT auxiliar na redação técnica ou na revisão crítica de sensibilidade — mantendo o aviso obrigatório de que os modelos ainda não foram validados em planta industrial real.

---

## 6.3 Integração remota futura (Gate 3 — após OAuth 2.1)
Quando o backend contar com autenticação OAuth 2.1 e endpoint HTTPS autorizado (`https://<DOMINIO_CORPORATIVO>/mcp`), será possível conectar o CoreMiner diretamente como **App/Connector MCP** ou via especificação `web/openapi.json` (ver [integrations/chatgpt/README.md](../../../../integrations/chatgpt/README.md)).

---

## 6.4 Segurança e limites
- **Nunca** cole planilhas industriais confidenciais em contas pessoais do ChatGPT sem contrato corporativo com *Zero Data Retention* (ZDR).
- **Nunca** aceite valores de `P80`, carga circulante ou balanço de massa calculados "de cabeça" pelo ChatGPT sem executar o CoreMiner-Sim.
