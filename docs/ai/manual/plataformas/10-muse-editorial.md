# 10. Muse (Coordenação Editorial & *CoreMiner AI Academy*)

> **Status real na `v0.4.0`:** o **Muse** é o agente coordenador editorial e audiovisual do CoreMiner (`@coreminer.sim` e *CoreMiner AI Academy*), operando sob a governança multi-agente definida em `docs/governance/AGENT_RESPONSIBILITIES.md`.

---

## 10.1 Como o Muse se conecta ao ecossistema CoreMiner

Diferente das plataformas de simulação de processos (Capítulos 01–09), o Muse **não altera o solver nem executa merges técnicos**. Ele consome:
1. **Evidências versionadas no GitHub:** manual (`docs/ai/manual/`), currículo (`academy/CURRICULUM.md`), roteiros (`academy/scripts/`), estúdio reprodutível (`academy/videos/` com **Lemo-Opuscar + Manim**) e handoffs técnicos (`docs/governance/MUSE_HANDOFF_FASE1_VALIDADA.md`).
2. **Pasta oficial privada no Google Drive:** para relatórios semanais de métricas, revisão com o consultor ChatGPT, identidade visual oficial (`CoreMiner-identidade-oficial.png`) e aprovação final de Ricardo Olympio de Freitas.

---

## 10.2 Como usar o estúdio de vídeos tutoriais (`Lemo-Opuscar` + `Manim`)

1. Escreva ou atualize o roteiro em `academy/scripts/` sempre baseado em saídas reais do solver (nunca em valores inventados).
2. Reproduza o episódio piloto completo localmente:
   ```powershell
   uv run --no-sync python academy/videos/build_ep01.py
   ```
3. Inspecione obrigatoriamente a folha de contato (`academy/videos/out/contact_sheet_ep01.png`, regra de QA `NC-09`) antes de enviar qualquer vídeo para revisão ou publicação.

---

## 10.3 Regras editoriais invioláveis
- **Tela real obrigatória nos tutoriais:** todo vídeo tutorial deve exibir a **tela real em funcionamento de cada aplicativo** (CoreMiner Web, Excel Add-in, Claude Code, OpenCode, VS Code, etc.), usando Lemo-Opuscar para direção/enquadramento e Manim para a matemática — nunca simular telas ou saídas inexistentes.
- **Nenhuma animação conceitual** pode ser apresentada como saída numérica do solver oficial.
- **Disclaimer científico obrigatório** em toda peça com números: *Modelos verificados em conservação de massa e paridade code-to-code (King Cap. 10), mas ainda não validados com dados industriais reais de planta.*
- **Não divulgar recursos bloqueados** (ex.: Microsoft 365 Copilot corporativo ou reconciliação BILCO) como funcionalidades prontas em produção.
