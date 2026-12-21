# Guia por Plataforma de IA — CoreMiner-Sim (`v0.4.0`)

Cada capítulo abaixo segue o mesmo roteiro prático (**X.1 Como baixar e instalar**, **X.2 Como chamar e usar**, **X.3 Exemplos reais**, **X.4 Como verificar o solver oficial**, **X.5 Segurança e limites**, **X.6 Solução de problemas e desinstalação**), para que você consulte diretamente a IA que utiliza no dia a dia.

> **Regra de honestidade técnica:** todas as plataformas abaixo conectam-se ao **mesmo núcleo oficial do CoreMiner-Sim** (`55` equipamentos nativos, `15` ferramentas MCP na `v0.4.0`, `COREMINER_DISABLE_USER_MODELS=1`). Nenhum capítulo afirma homologação em produção ou benchmark de LLM que ainda não foi executado.  
> **Aviso científico obrigatório:** *Modelos verificados em conservação de massa e paridade code-to-code (King Cap. 10), mas ainda não validados com dados industriais reais de planta.*

---

## Índice de Plataformas

| Cap. | Plataforma | Mecanismo Principal | Status Real na `v0.4.0` (`45f193e`) | Custo Adicional |
|---|---|---|---|---|
| [01](./01-microsoft-365-copilot.md) | **Microsoft 365 Copilot & Excel** | Excel Add-in Office.js (local HTTPS) + Declarative Agent / OpenAPI | Excel proxy HTTP/HTTPS TLS real validado (**Nível 6 `PENDENTE`**); M365 Copilot **bloqueado por tenant Entra ID / Gate 3** | `\$0` (local) / licença M365 (corporativo) |
| [02](./02-claude-code.md) | **Claude Code & Claude Desktop** | MCP `stdio` + `skills/` | **Conexão MCP `stdio` verificada** no Claude Code `2.1.332` (`√ Connected`); execução por LLM não benchmarkada | Assinatura/conta Claude |
| [03](./03-openai-codex.md) | **OpenAI Codex** | MCP `stdio` + `AGENTS.md` + `skills/` | Compatível mediante configuração (`stdio` `2025-03-26`) | Conta OpenAI / Codex |
| [04](./04-vscode-cursor-windsurf.md) | **VS Code (GitHub Copilot), Cursor, Windsurf & Cline** | `.vscode/mcp.json` / MCP `stdio` + `skills/` | Compatível mediante configuração (`stdio` `2025-03-26`) | `\$0` a assinatura do editor |
| [05](./05-google-antigravity.md) | **Google Antigravity & Gemini** | `GEMINI.md` + `.agents/skills/` + `skills/` + MCP `stdio` | Fluxo local validado no Antigravity; cliente Gemini CLI externo mediante configuração | Conta Google / Antigravity |
| [06](./06-chatgpt.md) | **ChatGPT** | Fluxo local CLI/Excel + MCP remoto/OpenAPI (futuro Gate 3) | Uso assistido por arquivos/CLI disponível; conector remoto **bloqueado até OAuth 2.1 (Gate 3)** | Conta ChatGPT |
| [07](./07-deepseek.md) | **DeepSeek** | Via cliente MCP `stdio` (OpenCode/Cline/Cursor) ou local via Ollama | Compatível mediante configuração (sem teste E2E com LLM DeepSeek) | API DeepSeek ou `\$0` local |
| [08](./08-manus.md) | **Manus** | MCP `stdio` / fluxo CLI local | Compatível mediante configuração (sem teste E2E automatizado no Manus) | Conta Manus |
| [09](./09-opencode-e-modelos-locais.md) | **OpenCode, Ollama & LM Studio** | MCP `stdio` local + `OLLAMA_NO_CLOUD=1` | **Conexão MCP `stdio` verificada** no OpenCode `1.19.6` (`✓ connected`); execução com LLM local ainda não testada | **`\$0`** |
| [10](./10-muse-editorial.md) | **Muse (Editorial & AI Academy)** | Governança GitHub + Drive + Lemo-Opuscar/Manim | Fluxo editorial ativo (`@coreminer.sim`); roteiros AI em estágio experimental | `\$0` |
