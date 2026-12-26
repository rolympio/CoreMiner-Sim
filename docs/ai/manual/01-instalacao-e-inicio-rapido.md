# Capítulo 1 — Instalação e Início Rápido

Este capítulo mostra como instalar o ambiente local do **CoreMiner-Sim** com todos os recursos de IA (API Python, CLI `coreminer`, MCP Server e 16 Agent Skills) sem depender de serviços pagos nem enviar dados para a nuvem.

---

## 1. Pré-requisitos

- **Sistema operacional:** Windows 10/11, Linux ou macOS.
- **Python:** versão **3.12+** (gerenciado automaticamente pelo `uv`).
- **`uv` (gerenciador Python):** instale em [docs.astral.sh/uv](https://docs.astral.sh/uv/) ou via `winget install astral-sh.uv` no Windows.
- **Git:** para clonar o repositório oficial.
- *(Opcional, apenas para interface web ou suplemento Excel local)* **Node.js 20+**.

> **Instalador Windows `v0.4.0` (app desktop/web + backend HTTP `/mcp`):** já está disponível em [GitHub Releases — CoreMiner-Sim v0.4.0](https://github.com/rolympio/CoreMiner-Sim/releases/tag/v0.4.0) (`CoreMinerSim-Setup-0.4.0.exe`). Para utilizar a **CLI `coreminer`**, o servidor **MCP `stdio`**, a **API Python (`import coreminer`)**, as **16 Agent Skills** e o **Excel Add-in local**, utilize a instalação via `uv` abaixo.

---

## 2. Instalação Local Reprodutível

```powershell
# 1. Clonar o repositório oficial
git clone https://github.com/rolympio/CoreMiner-Sim.git
cd CoreMiner-Sim

# 2. Sincronizar o ambiente Python 3.12 travado pelo uv.lock
uv sync --locked

# 3. Conferir a instalação da CLI oficial
uv run --no-sync coreminer --version
```

**Saída esperada:** `coreminer 0.4.0` (ou a versão vigente em `pyproject.toml`).

---

## 3. Verificação em 60 Segundos (3 Comandos Reais)

### Passo 1 — Listar os 55 equipamentos nativos

```powershell
uv run --no-sync coreminer equipment --json
```

Confirma que todos os 55 modelos nativos (cominuição, classificação, concentração gravítica, flotação, separação magnética, desaguamento, pelotização e controle de fluxo) estão carregados a partir dos `entry-points` oficiais.

### Passo 2 — Gerar e simular o circuito demonstrativo oficial

```powershell
# Criar arquivo de projeto demonstrativo (moinho de bolas + hidrociclone Plitt em circuito fechado)
uv run --no-sync coreminer init circuito_exemplo.json

# Executar o solver oficial Wegstein e receber saída estruturada em JSON
uv run --no-sync coreminer simulate circuito_exemplo.json --json
```

**Resultados de referência comprovados no circuito demonstrativo oficial:**
- **Convergência:** `12` iterações (método de Wegstein).
- **Correntes:** `5` correntes resolvidas.
- **Granulometria do produto (Overflow):** `P80 = 106,67155647799014 µm`.
- **Resíduo global de balanço de massa:** `2,2120474e-9 t/h` (`< 1e-8 t/h`).

### Passo 3 — Validar a comunicação MCP (`stdio` + `POST /mcp`)

```powershell
uv run --no-sync python integrations/verify_mcp_connection.py
```

**Saída esperada:** `"all_passed": true`, `15` ferramentas expostas em `stdio` e `HTTP` na `v0.4.0`, e `"stdio_vs_http_abs_diff_um": 0.0`.

---

## 4. Iniciar a Interface Web / API REST + MCP HTTP Local

Para usar a interface gráfica web ou conectar clientes HTTP locais em `127.0.0.1:8000`:

```powershell
$env:COREMINER_DISABLE_USER_MODELS = "1"
uv run --no-sync uvicorn coreminer.api:app --host 127.0.0.1 --port 8000
```

> **Segurança padrão:** o backend aceita exclusivamente cabeçalhos `Host` e `Origin` de loopback (`127.0.0.1` / `localhost` / `[::1]`) e rejeita `file_path` no transporte HTTP MCP. Nunca exponha a porta `8000` diretamente em rede externa sem OAuth 2.1 / Entra ID (Gate 3).

---

## 5. Desinstalação Limpa

1. Encerre eventuais processos `uvicorn` ou `coreminer mcp`.
2. Caso tenha registrado o servidor MCP no Claude Code, remova com `claude mcp remove coreminer -s local`.
3. Caso tenha testado o suplemento Excel local, execute `D:\ExcelCatalogoCoreMiner\desinstalar-catalogo-excel.ps1` como Administrador.
4. Remova a pasta clonada `CoreMiner-Sim/` (nenhum arquivo de configuração do sistema é alterado pela instalação `uv`).
