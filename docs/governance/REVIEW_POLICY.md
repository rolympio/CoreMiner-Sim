---
status: active
effective_date: 2026-12-20
reference_commit: 37133f8
---

# Política de Revisão, Pontos de Controle (Gates 0–7) e Pull Requests

## 1. Fluxo Obrigatório de Desenvolvimento (20 Etapas)

Para toda funcionalidade ou alteração relevante no CoreMiner-Sim:

1. Compreender o problema e consultar `docs/knowledge/`.
2. Investigar o código existente (`src/coreminer/`, `web/`, `tests/`).
3. Elaborar proposta técnica (e ADR em `docs/adr/` se arquitetural).
4. Identificar riscos e registrar em `RISK_REGISTER.md`.
5. Definir critérios objetivos de aceitação.
6. Solicitar revisão do consultor (`ChatGPT`) quando classificada como crítica ou Gate.
7. Aguardar decisão real nas etapas bloqueantes (atividades independentes não bloqueadas podem avançar em paralelo).
8. Implementar em branch dedicada (nunca direto em `main`).
9. Executar suíte completa de verificação (`ruff`, `mypy`, `pytest`, `eslint`, `prettier`, `vitest`, `build`).
10. Produzir evidências reproduzíveis (saídas numéricas, resíduos, tempos, logs).
11. Abrir Pull Request estruturado (ver Seção 4).
12. Solicitar revisão independente (subagente auditor + consultor ChatGPT em mudanças críticas).
13. Corrigir todos os problemas identificados.
14. Reexecutar toda a suíte de testes após as correções.
15. Obter aprovação aplicável (técnica do consultor e/ou administrativa de Ricardo).
16. Integrar à `main` (sem force push, preservando histórico).
17. Verificar CI/CD verde pós-merge (`ci.yml` / `licensing-evidence.yml`).
18. Atualizar `docs/knowledge/`, `docs/models/`, `PROJECT_STATUS.md` e `DECISION_LOG.md`.
19. Comunicar ao Muse (via issue `agente:muse` + referência no Drive quando houver impacto educacional/audiovisual).
20. Registrar conclusão e atualizar `state/processed_messages.json`.

---

## 2. Classificação de Alterações Críticas (Revisão Independente Obrigatória)

Qualquer PR tocando uma ou mais áreas abaixo é **CRÍTICO** e exige revisão independente vinculada ao commit exato:

- Equações matemáticas de equipamentos (`src/coreminer/equipments/*.py`)
- Solver de circuitos e ponto fixo (`src/coreminer/solver/*.py`)
- Métodos numéricos, otimização e dimensionamento (`src/coreminer/design/*.py`)
- Calibração e futura reconciliação (`src/coreminer/calibration.py`)
- Segurança, sanitização de planilhas, execução de código e autenticação (`template.py`, `mapping.py`, `spreadsheet.py`, `user_models.py`, `api.py`)
- APIs públicas (`src/coreminer/__init__.py`, `api.py`, `web/openapi.json`, futura CLI)
- MCP Server e integrações de IA / Microsoft 365 Copilot / Excel Add-in
- Licenciamento (`LICENSE`, `LICENSING.md`, `COMMERCIAL-LICENSING.md`, `CLA.md`, `docs/licensing/*`)
- Empacotamento e distribuição (`coreminer.spec`, `installer/coreminer.iss`, `.github/workflows/release.yml`)

---

## 3. Pontos de Controle Obrigatórios (Gates 0 a 7)

| Gate | Nome | Escopo Obrigatório de Revisão pelo Consultor | Estado Atual (2026-12-20) |
|---|---|---|---|
| **Gate 0** | **Imersão no CoreMiner** | Inventário científico (55 modelos), arquitetura, `docs/knowledge/` (15 docs), skill `coreminer-project-expert`, testes/simulações de referência, limitações e governança. **Bloqueia alterações críticas.** | **PRONTO PARA REVISÃO** (submetido via issue de teste/Gate 0) |
| **Gate 1** | **Arquitetura de integração com IA** | API Python pública, CLI, REST corporativa, MCP Dual-Transport, Agent Skills, importação inteligente, Microsoft 365 Copilot, segurança e matriz multiplataforma. | Pendente (plano já redigido em artefato; aguarda Gate 0 + aprovação) |
| **Gate 2** | **Primeira demonstração funcional** | Validação ponta a ponta: *Planilha desorganizada → interpretação → validação determinística → projeto CoreMiner → execução real do solver → relatório reproduzível*. | Pendente |
| **Gate 3** | **Integração Microsoft 365** | Declarative Agent, Excel Task Pane Add-in (NAA), Copilot Studio (se aplicável), Teams, SharePoint, Entra ID OBO, permissões, segurança corporativa e testes reais. | Pendente |
| **Gate 4** | **Integrações multiplataforma** | Claude, ChatGPT, Gemini/Antigravity, GitHub Copilot, OpenCode e modelos locais *air-gapped* (Ollama/vLLM). | Pendente |
| **Gate 5** | **Validação científica** | Benchmark Runner (`tier-1`/`tier-2`/`tier-3`), equações, conservação de massa, convergência, resíduos, reprodutibilidade e limitações explícitas. | Pendente |
| **Gate 6** | **Segurança e distribuição** | Credenciais, dependências, SBOM, fechamento de licenciamento (`RELEASE-GATES.md`), Code Signing, instaladores, documentação e governança corporativa. | Pendente |
| **Gate 7** | **Release e educação** | Release oficial, documentação reconciliada, videoaulas, materiais do Muse, comunicação pública e evidências de funcionamento. | Pendente |

---

## 4. Pacote Obrigatório em Pull Requests

Todo PR crítico deve conter no corpo:
1. **Contexto e justificativa** (link para issue/Gate/ADR);
2. **Resumo do diff** e arquivos principais alterados;
3. **Testes executados** (comandos reais + contagens + cobertura);
4. **Resultados numéricos e comparação antes vs. depois** (quando alterar cálculo, solver ou performance);
5. **Evidências de execução** reproduzíveis;
6. **Análise de riscos**;
7. **Procedimento explícito de rollback** (`git revert <sha>` ou feature flag).

### Vínculo ao Commit e Proteções do GitHub
- Toda revisão do consultor registra o **SHA do commit analisado**. Se novos commits alterarem substancialmente a lógica, uma nova revisão deve ser solicitada.
- **Regra sobre proteções do GitHub:** aprovação registrada em comentário **não** substitui aprovações formais configuradas no GitHub. Como a auditoria de 2026-12-20 detectou que `main` atualmente **não possui branch protection nem rulesets**, recomenda-se ao mantenedor ativar proteção formal em `main` imediatamente (ver `RISK_REGISTER.md` — `GOV-R01`).
