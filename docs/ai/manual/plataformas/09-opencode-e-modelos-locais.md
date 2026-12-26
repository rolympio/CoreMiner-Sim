# 9. OpenCode, Ollama & LM Studio (Execução Local / Offline)

> **Status real na `v0.4.0`:**
> - **OpenCode (`1.19.6`):** **conexão MCP `stdio` verificada localmente** (`opencode mcp list --pure` → `✓ coreminer connected`). **Limite:** comprova conexão/handshake MCP `stdio`, não execução autônoma por LLM nem isolamento *air-gap* completo do host.
> - **Ollama (`0.40.16`) & LM Studio:** compatíveis mediante configuração (ainda sem benchmark de LLM local executado neste repositório).

---

## 9.1 Como baixar e instalar (custo adicional `\$0`)

### Passo 1 — Sincronizar o CoreMiner-Sim
```powershell
git clone https://github.com/rolympio/CoreMiner-Sim.git
cd CoreMiner-Sim
uv sync --locked
```

### Passo 2 — Instalar o OpenCode e configurar o MCP `coreminer`
1. Instale o OpenCode (`npm install -g opencode-ai`).
2. Copie [integrations/opencode/opencode.json](../../../../integrations/opencode/opencode.json) para a raiz do seu projeto e ajuste o caminho absoluto do repositório:
   ```json
   {
     "mcp": {
       "coreminer": {
         "type": "local",
         "command": ["uv", "--directory", "D:/Repos/CoreMiner-Sim", "run", "--no-sync", "coreminer", "mcp"],
         "environment": {
           "COREMINER_DISABLE_USER_MODELS": "1"
         }
       }
     }
   }
   ```
3. Valide a conexão MCP (sem consumir nuvem nem LLM):
   ```powershell
   opencode mcp list --pure
   ```
   Saída esperada: `✓ coreminer connected`.

### Passo 3 — *(Opcional)* Configurar LLM 100% local (Ollama ou LM Studio)
- **Ollama:** defina `OLLAMA_NO_CLOUD=1` antes de iniciar o serviço (`ollama serve`), baixe um modelo com suporte a *tool calling* compatível com seu hardware e aponte o OpenCode para o endpoint local `http://127.0.0.1:11434/v1`.
- **LM Studio:** habilite o servidor local OpenAI-compatible em `127.0.0.1:1234` e conecte o OpenCode/Cline ao endpoint local.
- *(Transparência: referências como "30B / 64K de contexto" são apenas heurísticas preliminares — ainda não há benchmark de modelos locais versionado neste repositório.)*

---

## 9.2 Como chamar e usar

No terminal do projeto, execute `opencode` e interaja em português:
- *"Use `inspect_dataset` na planilha local `ensaio.xlsx`, liste alertas de segurança e aguarde minha confirmação das colunas."*
- *"Execute `run_simulation` no projeto oficial e exporte o resultado com `coreminer export`."*
- *"Consulte `list_topology_rules` e rode `synthesize_circuit` para explorar topologias de concentração."*

---

## 9.3 Segurança, limites e desinstalação
- Esta é a **arquitetura recomendada como base para ambientes com dados industriais sensíveis**, pois o motor `coreminer mcp` (`stdio`) não abre portas TCP e o LLM local não envia dados para terceiros (desde que o host e o cliente estejam configurados sem telemetria/nuvem).
- **Desinstalação:** remova a entrada `"coreminer"` do `opencode.json` e, se desejar, remova os modelos baixados com `ollama rm <modelo>`.
