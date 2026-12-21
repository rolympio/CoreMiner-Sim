# CoreMiner-Sim — Excel Office.js Add-in (`integrations/excel/`)

Suplemento lateral (*Task Pane Add-in*) em português brasileiro para **Microsoft Excel Desktop** e **Excel na Web**, conectado exclusivamente ao backend oficial do **CoreMiner-Sim** (`/api/*` e `/mcp` Streamable HTTP).

> **Princípio científico inegociável:** Este suplemento **não contém nenhuma equação científica em JavaScript/TypeScript**. Todo cálculo de P80, balanço de massa, hidrociclone, moagem, calibração ou otimização é executado pelo núcleo oficial Python do CoreMiner-Sim. Modelos ainda **não validados com dados industriais reais de planta**.

---

## 1. Compatibilidade de Manifesto no Ambiente Verificado

Na estação Windows auditada, o Excel Desktop instalado é **Office `ProPlus2024Volume` (Build `16.0.17932.21222`)**:
- O **Unified Manifest (`manifest.json`)** da Microsoft exige assinatura Microsoft 365 + **Build `18407.20002+` (Versão 2501+)** — portanto **não carrega** em `ProPlus2024Volume`.
- O **Manifesto XML (`manifest.xml`, `offappmanifest.xsd`)** funciona em **Office 2024 Volume/Perpetual, Microsoft 365 Desktop e Excel na Web**, permitindo sideload local **a custo `\$0`** via **Catálogo de Pasta Compartilhada Confiável** (*Trusted Add-in Catalog*).

---

## 2. Funcionalidades Implementadas no MVP (18/18 Requisitos)

1. Manifesto XML instalável para desenvolvimento (`manifest.xml`) com ícones oficiais (`assets/icon-{16,32,64,80}.png`).
2. Painel lateral Office.js (`public/taskpane.html`, `src/taskpane.ts`, `src/office-bridge.ts`).
3. Interface 100% em português brasileiro com unidades explícitas, separador decimal pt-BR e identidade visual oficial (`web/src/tokens.css`).
4. Configuração do endereço da API (padrão `/coreminer-api` via proxy mesma origem em `scripts/dev-server.mjs`) e token Bearer opcional em memória.
5. Teste de conectividade combinando `GET /api/health` + MCP `initialize` + `tools/list`.
6. Leitura somente-leitura do intervalo selecionado (`Excel.run` → `getSelectedRange()`).
7. Leitura dos nomes das abas (`worksheets`) e leitura opcional da aba inteira utilizada.
8. Inspeção inteligente via MCP `inspect_dataset` (sem alterar a aba original).
9. Identificação assistida de colunas, linhas de cabeçalho, unidades e tipo de distribuição.
10. Pré-visualização segura via `textContent` (proteção XSS) com ocultação de conteúdo suspeito (`SUSPICIOUS_TEXT_IN_CELL`, ex.: `Underflow!D16`).
11. Formulário de mapeamento assistido com **confirmação humana obrigatória** antes da importação.
12. Validação granulométrica oficial via MCP `validate_dataset` / `import_dataset` (rejeita `NON_MONOTONIC_PASSING`, nunca inventa dados ausentes).
13. Importação rastreável com cálculo de P80 exclusivo pelo núcleo `SizeGrid`.
14. Execução do solver oficial Wegstein (`CoreMiner.Simulate`, `CoreMiner.Hydrocyclone`, `CoreMiner.MassBalance`, projeto exemplo oficial).
15. Apresentação acessível de correntes, indicadores por equipamento, iterações, resíduo global e avisos.
16. Exportação para **nova aba** (`CoreMiner_HHMMSS`) protegida contra **Excel Formula Injection** (`sanitizeCellForExcel`), preservando intacta a planilha original.
17. Rastreabilidade completa (`TraceableRunRecord`: timestamp UTC, versão do CoreMiner, origem, operação, resíduo, avisos e `validation_notice`).
18. Tratamento explícito de erros HTTP, JSON-RPC, MCP, CORS/rede e Office.js (`CoreMinerApiError`).

### Funções Planejadas (`src/coreminer-functions.ts` — 100% Delegadas ao Backend)

| Função | Ferramenta Oficial no Backend | Estado Atual |
|---|---|---|
| `CoreMiner.InspectDataset` | MCP `inspect_dataset` | Adaptador TS implementado e testado contra backend real |
| `CoreMiner.P80` | MCP `import_dataset` (`SizeGrid.p80`) | Adaptador TS implementado e testado contra backend real |
| `CoreMiner.MassBalance` | MCP `run_simulation` (`core.mixer` + `core.splitter`) | Adaptador TS implementado e testado contra backend real |
| `CoreMiner.Hydrocyclone` | MCP `get_model_parameters` + `run_simulation` (`grinding.plitt_cyclone`) | Adaptador TS implementado e testado contra backend real |
| `CoreMiner.Simulate` | MCP `run_simulation` | Adaptador TS implementado e testado contra backend real |

---

## 3. Instalação e Execução Local (Custo `\$0`)

### Passo 1 — Iniciar o backend oficial do CoreMiner-Sim (local)
```powershell
$env:COREMINER_DISABLE_USER_MODELS = "1"
uv run uvicorn coreminer.api:app --host 127.0.0.1 --port 8000
```

### Passo 2 — Compilar o suplemento Excel
```powershell
cd integrations/excel
npm install
npm run build
npm run typecheck
npm run validate:manifest
```

### Passo 3 — Certificado HTTPS local para o Excel Desktop (obrigatório pelo Office.js)
O WebView2 do Excel Desktop exige `https://localhost:3443`. Gere um certificado autoassinado confiável apenas na máquina local (ex.: via `mkcert` ou PowerShell `New-SelfSignedCertificate`) e salve em:
- `integrations/excel/.certs/localhost.pem`
- `integrations/excel/.certs/localhost-key.pem`

*(A pasta `.certs/` está no `.gitignore` e nunca é versionada.)*

### Passo 4 — Subir o servidor HTTPS + proxy mesma origem (`/coreminer-api/*`)
```powershell
cd integrations/excel
npm run dev
```
O proxy mesma origem (`scripts/dev-server.mjs`) escuta exclusivamente em loopback (`127.0.0.1`), valida destino loopback em `COREMINER_API_URL`, valida `Host` antes de qualquer rota (inclusive estáticos), exige `Origin` exato de mesma origem (esquema + host + porta) em todo `POST`, restringe `GET` sem `Origin` às leituras locais permitidas, aplica teto de 5 MB, repassa o `Origin` validado ao backend e libera apenas 5 pares `(método, rota)`:

| Método | Rota no Proxy (`/coreminer-api` + rota) | Justificativa |
|---|---|---|
| `GET` | `/api/health` | Teste de conectividade e versão do backend |
| `GET` | `/api/projects/example` | Carregamento do circuito demonstrativo oficial |
| `POST` | `/mcp` | Ferramentas MCP oficiais (`initialize`, `tools/list`, `tools/call`) |
| `POST` | `/api/simulate` | Conferência de paridade REST == MCP |
| `POST` | `/api/export/xlsx` | Exportação `.xlsx` gerada pelo backend |

Qualquer outra rota (incluindo `/api/user-models/reload`) retorna `403`, método inválido em rota permitida retorna `405` e nunca é emitido CORS irrestrito. Ver `docs/integrations/microsoft/BACKEND_DEPENDENCIES.md`.

### Passo 5 — Sideload no Excel Desktop Windows (`ProPlus2024Volume` ou M365)
1. Crie uma pasta local dedicada (ex.: `D:\ExcelCatalogoCoreMiner`) e copie **apenas** `integrations/excel/manifest.xml` para dentro dela.
2. Compartilhe a pasta na rede local para o próprio usuário (`\\<SEU_PC>\ExcelCatalogoCoreMiner`).
3. No Excel Desktop: **Arquivo → Opções → Central de Confiabilidade → Configurações da Central de Confiabilidade → Catálogos de Suplementos Confiáveis**.
4. Insira a URL de rede (`\\<SEU_PC>\ExcelCatalogoCoreMiner`), clique em **Adicionar catálogo**, marque **Mostrar no Menu** e reinicie o Excel.
5. No Excel: **Inserir → Meus Suplementos → PASTA COMPARTILHADA → CoreMiner-Sim → Adicionar**.
6. Na aba **Página Inicial**, clique em **Abrir CoreMiner**.

---

## 4. Testes Automatizados

```powershell
cd integrations/excel
npm test          # Testes unitários, mocks Office.js, Formula Injection e manifestos
npm run test:backend  # Testes reais contra uvicorn coreminer.api:app + proxy + Auditoria 002
```

---

## 5. Desinstalação

1. No Excel Desktop: **Arquivo → Opções → Central de Confiabilidade → Catálogos de Suplementos Confiáveis**, remova o catálogo compartilhado e reinicie o Excel.
2. Remova a cópia de `manifest.xml` da pasta compartilhada e, opcionalmente, exclua `integrations/excel/.certs/`, `dist/` e `node_modules/`.

---

## 6. Estado Honesto de Validação (Matriz de 9 Níveis)

Ver [VALIDATION_MATRIX.md](../../docs/integrations/microsoft/VALIDATION_MATRIX.md):
- **Níveis 1 a 5 (Documentada, Implementada, Compilada, Testada com mocks, Testada com backend real):** **ATENDIDOS** com evidências automatizadas.
- **Níveis 6 a 9 (Aplicativo Excel Desktop/Web real via sideload, Autenticação Entra ID NAA, E2E no host Microsoft, Produção):** **PENDENTES** (requerem confiança local do certificado HTTPS + sideload manual no Excel Desktop e, para corporativo, tenant Entra ID).
