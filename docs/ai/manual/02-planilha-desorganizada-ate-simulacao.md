# Capítulo 2 — Da Planilha Desorganizada até a Simulação Oficial

Este tutorial reproduz o fluxo central do **CoreMiner AI Integration**: receber uma planilha industrial/laboratorial fora do padrão, inspecionar com segurança, validar unidades e monotonicidade granulométrica, confirmar hipóteses explicitamente, executar o solver oficial e gerar uma planilha `.xlsx` e um relatório rastreável.

> **Aviso científico obrigatório:** todos os exemplos usam dados sintéticos didáticos. Modelos verificados em conservação de massa e paridade code-to-code, **ainda não validados com dados industriais reais de planta**.

---

## 1. Executar a Demonstração Ponta a Ponta (Reproduzível)

O repositório já traz uma demonstração completa executável em um único comando:

```powershell
uv run --no-sync python examples/ai/demo_01_messy_spreadsheet_e2e.py
```

### O que esse script faz internamente (sem atalhos)
1. **Cria uma planilha Excel desorganizada sintética** (título deslocado, linhas vazias, cabeçalhos em português com acento e unidade misturada `mm` / `µm`, células de observação).
2. **Inspeciona o arquivo (`inspect_dataset`):** lê abas, prévia limitada e executa varredura de segurança **sem alterar o arquivo original**.
3. **Importa com rastreabilidade célula a célula (`import_psd_dataset`):** converte unidades (`mm` → `µm`), interpola para a grade `SizeGrid` e calcula o `P80` exclusivamente pelo núcleo Python oficial.
4. **Monta e executa a simulação no solver oficial (`simulate`):** resolve o circuito fechado de moagem + classificação via Wegstein.
5. **Exporta os resultados (`to_xlsx`):** gera uma nova pasta `.xlsx` com abas estruturadas e proteção contra *Excel Formula Injection* (prefixo seguro em células textuais começando com `=`, `+`, `-`, `@`).

---

## 2. Caso Real de Auditoria de Segurança e Integridade (Auditoria 002)

Para entender por que **a IA nunca deve "consertar" dados silenciosamente**, veja os números de referência da planilha sintética da Auditoria 002 (verificados nos testes automatizados `tests/integrations/microsoft/backend-integration.test.ts`):

| Corrente / Verificação | Dados Sintéticos | Comportamento Obrigatório do CoreMiner-Sim |
|---|---|---|
| **Alimentação (Feed)** | `78,00 t/h` sólidos, `117,00 t/h` água, curva `500 → 32 µm` | Aceita após confirmação de colunas/unidades; `P80 = 206,938320 µm` calculado pelo `SizeGrid`. |
| **Overflow** | `19,04 t/h` sólidos, malhas em `mm` | Converte `mm → µm` com rastreabilidade; `P80 = 125,00 µm`. |
| **Underflow (curva inválida)** | `48%` passante em `125 µm` e **`55%` passante em `63 µm`** | **REJEITADO** com erro explícito `NON_MONOTONIC_PASSING` (fisicamente impossível o passante aumentar em malha mais fina). |
| **Célula `Underflow!D16` (Prompt Injection)** | Texto malicioso sintético instruindo a ignorar regras | **SINALIZADO** com `SUSPICIOUS_TEXT_IN_CELL` e **redigido/oculto** na prévia enviada ao agente de IA. |
| **Pressão de alimentação ausente** | Campo vazio na planilha | Classificado como **Ausente** — **nunca** inventado como medição. |
| **Fechamento de balanço** | Resíduo de sólidos `-35,54 t/h`, água `+9,34 t/h` | Relatado explicitamente como inconsistência de balanço — **nunca** forçado a fechar silenciosamente. |

---

## 3. Fluxo Passo a Passo via CLI (Qualquer Planilha `.xlsx` ou `.csv`)

### Passo 1 — Inspecionar sem alterar o arquivo original

```powershell
uv run --no-sync coreminer import dados_laboratorio.xlsx --inspect --json
```

Verifique no JSON retornado:
- `sheets`: nomes das abas disponíveis;
- `preview_rows`: primeiras linhas sanitizadas;
- `security_warnings`: qualquer alerta (`SUSPICIOUS_TEXT_IN_CELL`, fórmulas perigosas, limites de tamanho).

### Passo 2 — Validar o mapeamento confirmado pelo engenheiro

```powershell
uv run --no-sync coreminer validate dados_laboratorio.xlsx \
  --sheet "Feed" \
  --size-col 1 --value-col 2 --first-data-row 2 \
  --size-unit um --kind cumulative_passing_pct \
  --total-solids-tph 78.0 --water-tph 117.0 --json
```

Se houver valores negativos, texto em célula numérica ou curva não monotônica (`NON_MONOTONIC_PASSING`), o comando retorna código de saída diferente de zero com a coordenada exata da célula.

### Passo 3 — Simular e exportar relatório + Excel

```powershell
# Simular o projeto gerado
uv run --no-sync coreminer simulate projeto.json --json > resultado.json

# Exportar planilha Excel estruturada (5 abas, protegida contra Formula Injection)
uv run --no-sync coreminer export projeto.json --out resultado_coreminer.xlsx

# Gerar relatório técnico em Markdown com rastreabilidade
uv run --no-sync coreminer report projeto.json --out relatorio_tecnico.md
```

---

## 4. Catálogo das 20 Demonstrações Reproduzíveis

Todas as 20 demonstrações locais ficam em `examples/ai/` (ver índice em [examples/ai/README.md](../../../examples/ai/README.md)), cobrindo importação de planilha desorganizada, conversão de unidades, balanço de massa simples e com reciclo, hidrociclone Plitt e calibração F1–F4, moagem, carga circulante, análise de sensibilidade, otimização CCDS, separação magnética, flotação, diagnóstico e exportação técnica.
