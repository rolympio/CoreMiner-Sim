# 7. DeepSeek

> **Status real na `v0.4.0`:** compatível mediante configuração por meio de clientes MCP `stdio` (OpenCode, Cline, Roo Code, Cursor) apontando para a API DeepSeek **ou** executando modelos DeepSeek localmente via Ollama/vLLM. **Limite:** ainda não houve benchmark E2E automatizado de *tool calling* com modelos DeepSeek neste repositório.

---

## 7.1 Como baixar e instalar

O DeepSeek Web não conecta servidores MCP locais diretamente. Para usar modelos DeepSeek com o CoreMiner-Sim oficial, escolha uma das duas vias:

### Via A — Cliente local (OpenCode / Cline / Cursor) + API DeepSeek
1. Sincronize o CoreMiner-Sim (`uv sync --locked`).
2. Instale um cliente compatível com MCP `stdio` (ex.: **OpenCode** ou extensão **Cline** no VS Code).
3. Configure o provedor **DeepSeek** (API OpenAI-compatible) com sua chave pessoal no cliente escolhido *(nunca grave chaves API dentro do repositório)*.
4. Registre o servidor MCP `coreminer` no cliente usando [integrations/opencode/opencode.json](../../../../integrations/opencode/opencode.json) (`COREMINER_DISABLE_USER_MODELS=1`).

### Via B — DeepSeek 100% local (sem envio de dados à nuvem)
1. Instale **Ollama** (`OLLAMA_NO_CLOUD=1`) ou **LM Studio** / **vLLM**.
2. Carregue um modelo aberto da família DeepSeek com suporte a *tool calling* compatível com sua GPU/RAM *(nota: nenhum porte mínimo de modelo foi ainda demonstrado por benchmark neste repositório)*.
3. Conecte o cliente **OpenCode** ao servidor local + MCP `coreminer` (`stdio`).

---

## 7.2 Como chamar e usar

No cliente configurado com o modelo DeepSeek + MCP `coreminer`:
- *"Chame `list_equipment_models` do CoreMiner e mostre os modelos de flotação e separação magnética."*
- *"Use `inspect_dataset` em `planilha_sintetica.xlsx`, reporte eventuais `security_warnings` e aguarde minha confirmação antes de chamar `import_dataset`."*
- *"Execute `run_simulation` no circuito exemplo e confirme que `global_residual_tph < 1e-8`."*

---

## 7.3 Segurança, privacidade e desinstalação
- **Aviso crítico de privacidade:** ao usar a API pública em nuvem da DeepSeek, os dados enviados no prompt trafegam para servidores externos. Para dados industriais confidenciais de mineração, utilize **exclusivamente** a **Via B (local/privada)** com `OLLAMA_NO_CLOUD=1` ou servidor vLLM corporativo.
- **Desinstalação:** remova a entrada `coreminer` do `opencode.json` / Cline e revogue sua chave API se não for mais utilizá-la.
