# Capítulo 3 — CLI, API Python e Servidor MCP

Todas as interfaces abaixo reutilizam **um único motor científico oficial** (`src/coreminer/solver/` e os 55 equipamentos em `src/coreminer/equipments/`). Nenhum segundo solver é criado.

---

## 1. CLI Oficial (`coreminer`)

Execute `uv run --no-sync coreminer --help` para listar os comandos. Todos os comandos de cálculo suportam `--json` para integração determinística com scripts e agentes:

| Comando | Finalidade | Exemplo |
|---|---|---|
| `coreminer init` | Cria projeto de exemplo válido | `uv run coreminer init exemplo.json` |
| `coreminer equipment` | Lista os 55 equipamentos e parâmetros | `uv run coreminer equipment --json` |
| `coreminer import` | Inspeciona ou importa `.xlsx`/`.csv`/`.tsv` | `uv run coreminer import lab.xlsx --inspect --json` |
| `coreminer validate` | Valida projeto ou tabela granulométrica | `uv run coreminer validate exemplo.json --json` |
| `coreminer simulate` | Executa o solver oficial Wegstein | `uv run coreminer simulate exemplo.json --json` |
| `coreminer sensitivity` | Varre um parâmetro numérico do equipamento | `uv run coreminer sensitivity exemplo.json --equip ... --param ...` |
| `coreminer calibrate` | Calibra fatores `F1..F4` do hidrociclone Plitt | `uv run coreminer calibrate --help` |
| `coreminer optimize` | Executa otimização de circuito (CCDS Etapa 1) | `uv run coreminer optimize --help` |
| `coreminer synthesize` | Sintetiza topologias de concentração (CCDS Etapa 2) | `uv run coreminer synthesize --help` |
| `coreminer benchmark` | Reproduz benchmarks científicos internos | `uv run coreminer benchmark --json` |
| `coreminer export` | Exporta projeto/resultados para `.xlsx` ou `.csv` | `uv run coreminer export exemplo.json --out saida.xlsx` |
| `coreminer report` | Gera relatório técnico rastreável em Markdown | `uv run coreminer report exemplo.json --out relatorio.md` |
| `coreminer mcp` | Inicia o servidor MCP oficial em modo `stdio` | `uv run coreminer mcp` |

---

## 2. API Python Pública (`import coreminer`)

O módulo raiz `src/coreminer/__init__.py` é livre de FastAPI/UI e pode ser importado diretamente em notebooks, pipelines científicos e automações:

```python
import coreminer

# 1. Carregar projeto demonstrativo oficial (5 correntes, circuito fechado)
project = coreminer.example_project()

# 2. Executar o solver oficial Wegstein
result = coreminer.simulate(project)

print(f"Iterações: {result.iterations}")
print(f"Resíduo global: {result.global_residual_tph:.3e} t/h")
for stream_id, stream in result.streams.items():
    print(stream_id, f"sólidos={stream.total_solids_tph:.2f} t/h", f"P80={stream.p80_um}")
```

**Principais funções públicas exportadas:** `example_project`, `simulate`, `solve`, `run_sensitivity`, `calibrate_cyclone`, `design_grinding`, `synthesize_circuit`, `inspect_dataset`, `import_psd_dataset`, `to_xlsx`, `to_csv`, `list_equipment_types`.

---

## 3. Servidor MCP Oficial (`coreminer-mcp`)

- **Especificação:** Model Context Protocol JSON-RPC 2.0 (`2025-03-26`).
- **Transportes suportados:**
  1. **`stdio` (local / sem rede — recomendado para dados sensíveis):** `uv run --no-sync coreminer mcp`
  2. **`Streamable HTTP` (loopback local):** `POST http://127.0.0.1:8000/mcp` (via `uvicorn coreminer.api:app`)
- **Cobertura de testes:** `100%` em `src/coreminer/mcp_server.py` + verificação de paridade `stdio == HTTP` (`0,0 µm` de diferença no circuito exemplo).

### As 15 Ferramentas MCP Tipadas (`v0.4.0`)

| Ferramenta MCP | Função |
|---|---|
| `list_equipment_models` | Lista os 55 equipamentos nativos e metadados |
| `get_model_parameters` | Retorna schema, unidades e defaults de um equipamento |
| `create_project` | Cria ou inicializa estrutura válida de projeto |
| `inspect_dataset` | Inspeciona `.xlsx`/`.csv` com detecção de `SUSPICIOUS_TEXT_IN_CELL` *(bloqueia `file_path` no transporte HTTP)* |
| `validate_dataset` | Valida colunas, unidades e monotonicidade (`NON_MONOTONIC_PASSING`) |
| `import_dataset` | Importa distribuição granulométrica e calcula `P80` via `SizeGrid` |
| `validate_flowsheet` | Valida topologia, conexões e parâmetros do circuito |
| `run_simulation` | Executa o solver oficial Wegstein e retorna correntes + resíduos |
| `run_sensitivity_analysis` | Executa varredura paramétrica controlada |
| `run_calibration` | Calibra fatores do modelo de Plitt contra dados experimentais |
| `run_optimization` | Executa busca/otimização dentro dos limites do CCDS (Etapa 1) |
| `synthesize_circuit` | Sintetiza e ranqueia topologias de concentração (CCDS Etapa 2, tetos de 120 s, 40 candidatos e 20 aberturas) |
| `list_topology_rules` | Lista gramática e regras de síntese de circuitos de concentração |
| `run_benchmark` | Executa benchmarks de referência (ex.: paridade King Cap. 10) |
| `generate_report` | Gera relatório técnico com proveniência e aviso científico obrigatório |

> **Variável de segurança obrigatória em qualquer ambiente MCP ou HTTP:** defina `COREMINER_DISABLE_USER_MODELS=1` para bloquear carregamento dinâmico de módulos Python externos (`user_models`).
