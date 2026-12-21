# CoreMiner AI Academy — Roteiros do Módulo 1 (Aulas 01–08)

> **Status editorial:** Rascunhos técnicos experimentais para produção com **Lemo-Opuscar + Manim** e revisão conjunta com o **Muse**. **Não constituem comunicado de release pública (`v0.4.0` bloqueada por `docs/licensing/RELEASE-GATES.md`).**  
> **Aviso científico obrigatório em todas as aulas com números:** *Modelos verificados em conservação de massa e paridade code-to-code (King Cap. 10), mas ainda não validados com dados industriais reais de planta.*

---

## Aula 01 — O que é o CoreMiner-Sim e o CoreMiner AI Integration *(Piloto Renderizado: `academy/videos/build_ep01.py`)*
- **Duração alvo:** ~55–65 s (tutorial compacto de demonstração) | **Ferramentas:** Lemo-Opuscar (planilha, arquitetura, encerramento) + Manim (curva PSD `P80` e convergência Wegstein).
- **Arco:** Planilha industrial desorganizada com pegadinha de segurança (`Underflow!D16`) → separação **IA interpreta / MCP orquestra / CoreMiner calcula** → curva granulométrica real com bloqueio `NON_MONOTONIC_PASSING` → circuito fechado de moagem (`12` iterações, `P80 = 106,67 µm`, resíduo `2,21e-9 t/h`) → exportação `.xlsx` segura + disclaimer científico.

## Aula 02 — Como a IA pode auxiliar a engenharia mineral (sem substituir o engenheiro)
- **Duração alvo:** 4–5 min | **Ferramentas:** Lemo-Opuscar (`instruction-manual` / `dataviz`).
- **Pontos-chave:** tarefas adequadas à IA (leitura de planilhas heterogêneas, organização de unidades, rascunho de topologias, síntese de relatórios) vs. tarefas proibidas à IA (inventar dados experimentais, estimar P80 "de cabeça", forçar fechamento de balanço).

## Aula 03 — Diferença entre IA generativa e simulação matemática determinística
- **Duração alvo:** 4–5 min | **Ferramentas:** Manim (equações de balanço de massa, Plitt e Wegstein) + Lemo-Opuscar.
- **Pontos-chave:** por que LLMs são probabilísticos e erram conservação de massa; demonstração prática da reprodutibilidade exata do solver oficial (`0,0 µm` de diferença entre CLI, API Python, REST e MCP).

## Aula 04 — O que são agentes de IA na prática da engenharia de processos
- **Duração alvo:** 4 min | **Ferramentas:** Lemo-Opuscar (`blueprint`).
- **Pontos-chave:** ciclo perceber → planejar → chamar ferramenta tipada → validar saída física → solicitar aprovação humana antes de alterar o circuito.

## Aula 05 — O que são Agent Skills (as 16 Skills do CoreMiner)
- **Duração alvo:** 5 min | **Ferramentas:** Lemo-Opuscar (`living-screencast` + cartões modulares).
- **Pontos-chave:** estrutura `skills/coreminer-*/SKILL.md`, carregamento progressivo de conhecimento, separação entre conhecimento de engenharia mineral e adaptadores de plataforma.

## Aula 06 — O que é MCP (Model Context Protocol `2025-03-26`)
- **Duração alvo:** 5 min | **Ferramentas:** Manim (diagrama JSON-RPC 2.0 `stdio` vs `POST /mcp`) + captura real de `integrations/verify_mcp_connection.py`.
- **Pontos-chave:** as 13 ferramentas tipadas do `coreminer-mcp`, conexão local verificada em Claude Code e OpenCode, e por que `mcp list` valida conexão (separado de benchmark de LLM).

## Aula 07 — O que é a API Python e a CLI `coreminer`
- **Duração alvo:** 5 min | **Ferramentas:** Lemo-Opuscar (`living-screencast`) + execução real de `coreminer init`, `coreminer simulate --json` e `import coreminer`.
- **Pontos-chave:** automação reprodutível em scripts e notebooks sem depender de interface gráfica nem de internet.

## Aula 08 — Como proteger dados industriais (Segurança desde a concepção)
- **Duração alvo:** 5 min | **Ferramentas:** Lemo-Opuscar (`instruction-manual` com quadros ✓/✗).
- **Pontos-chave:** modo local `stdio` sem rede, `COREMINER_DISABLE_USER_MODELS=1`, detecção de `SUSPICIOUS_TEXT_IN_CELL` (`Underflow!D16`), proteção OWASP contra *Excel Formula Injection* e proibição de envio de dados confidenciais sem política ZDR autorizada.
