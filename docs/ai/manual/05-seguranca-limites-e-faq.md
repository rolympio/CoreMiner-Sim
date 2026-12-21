# Capítulo 5 — Segurança, Limites Científicos e Solução de Problemas (FAQ)

---

## 1. Segurança de Dados Industriais

1. **Nunca envie dados confidenciais de planta para serviços de nuvem sem autorização formal** da sua organização e política *Zero Data Retention* (ZDR) contratada.
2. **Modo local sem rede (`stdio`):** o transporte `coreminer mcp` via `stdio` não abre nenhuma porta TCP e nunca envia dados pela internet.
3. **Bloqueio de código dinâmico (`COREMINER_DISABLE_USER_MODELS=1`):** obrigatório em qualquer servidor HTTP, MCP ou ambiente compartilhado para impedir carregamento arbitrário de plugins Python em `modelos/`.
4. **Proteções ativas na camada de importação e exportação:**
   - **Indirect Prompt Injection:** instruções suspeitas dentro de células de planilhas geram `SUSPICIOUS_TEXT_IN_CELL` e têm o conteúdo ocultado na prévia enviada a agentes.
   - **Excel Formula Injection / CSV Injection:** células textuais exportadas que iniciam com `=`, `+`, `-`, `@`, `\t` ou `\r` são neutralizadas.
   - **Limites de arquivo e `file_path`:** o transporte MCP HTTP rejeita leituras arbitrárias por `file_path` no disco do servidor e impõe limite de tamanho de payload (`5 MB` no proxy Excel).
   - **Preservação do original:** o CoreMiner nunca sobrescreve a planilha de entrada fornecida pelo usuário.

---

## 2. Limites Científicos e Funcionalidades Ainda Inexistentes

Consulte [docs/knowledge/KNOWN_LIMITATIONS.md](../../knowledge/KNOWN_LIMITATIONS.md) para a lista completa. Em resumo:

- **Validação industrial:** os modelos são verificados em conservação de massa e paridade code-to-code (King Cap. 10), mas **ainda não foram validados com dados industriais reais de planta**.
- **Regime permanente apenas:** não há simulação dinâmica no tempo nem controle PID/MPC em malha fechada.
- **Reconciliação estatística (BILCO / mínimos quadrados ponderados):** **ainda não implementada** — o software calcula e expõe resíduos de balanço de massa/água, sem ajustar medições por variância.
- **Revisões científicas em andamento:** as correções recentes de `SagMill v2` (`cone_morrell`, Issue #56) e indicadores de capacidade/carregamento (`SCI-R02`, Issue #59) já estão integradas na `main`, porém seguem em `AGUARDANDO EVIDÊNCIAS` na revisão científica independente.

---

## 3. Solução de Problemas (FAQ)

### Erro `NON_MONOTONIC_PASSING` ao importar planilha
A curva granulométrica possui porcentagem passante crescente ao diminuir a abertura da malha (ex.: `48%` em `125 µm` e `55%` em `63 µm`). Corrija o erro de digitação ou de peneiramento na planilha de origem — o CoreMiner nunca "corrige" a curva silenciosamente.

### Alerta `SUSPICIOUS_TEXT_IN_CELL` na prévia
Uma célula contém texto com padrão típico de instrução maliciosa (*prompt injection*). O conteúdo foi ocultado da prévia por segurança. Inspecione manualmente a coordenada informada (ex.: `Underflow!D16`) na planilha original.

### HTTP `403` no proxy local do Excel (`dev-server.mjs`)
Verifique se:
1. O endereço usado na requisição corresponde exatamente ao esquema, host e porta do servidor (`https://localhost:3443` em modo TLS; downgrade `http://` é bloqueado propositalmente com `403`).
2. A rota solicitada faz parte das 5 rotas permitidas (`GET /api/health`, `GET /api/projects/example`, `POST /mcp`, `POST /api/simulate`, `POST /api/export/xlsx`). Rotas administrativas como `/api/user-models/reload` retornam `403`.

### `claude mcp add` falha no Windows PowerShell 5.1 com `unknown option '--directory'`
O PowerShell 5.1 remove o separador `--` ao chamar wrappers `.ps1`. Use `claude mcp add-json --scope local coreminer ...` via Node/Git Bash ou consulte os comandos prontos em [integrations/claude/README.md](../../../integrations/claude/README.md).

### `uv run --no-sync` acusa `ModuleNotFoundError: coreminer`
Execute `uv sync --locked` uma vez na raiz do repositório para instalar o pacote editável e suas dependências no `.venv`.
