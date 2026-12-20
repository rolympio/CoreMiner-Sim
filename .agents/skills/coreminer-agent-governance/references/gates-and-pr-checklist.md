# Checklist Rápido — Gates 0–7, PR Crítico e Comunicação ao Muse

## Gates Obrigatórios
- **Gate 0 (Imersão):** `docs/knowledge/`, inventário 55 modelos, `coreminer-project-expert`, testes de referência, limitações. *Bloqueia alterações críticas.*
- **Gate 1 (Arquitetura IA):** API, CLI, MCP, Skills, Importação, M365 Copilot, Segurança, Multiplataforma.
- **Gate 2 (Demo Funcional):** Planilha desorganizada → IA → validação determinística → CoreMiner real → relatório reproduzível.
- **Gate 3 (Microsoft 365):** Declarative Agent, Excel Add-in (NAA), Copilot Studio/Teams/SharePoint, Entra ID, segurança.
- **Gate 4 (Multiplataforma):** Claude, ChatGPT, Gemini, GitHub Copilot, OpenCode, modelos locais air-gapped.
- **Gate 5 (Validação Científica):** Benchmarks, equações, massa, convergência, resíduos, reprodutibilidade, limitações.
- **Gate 6 (Segurança & Distribuição):** Credenciais, deps, licenciamento (`RELEASE-GATES.md`), Code Signing, instaladores.
- **Gate 7 (Release & Educação):** Release, docs, videoaulas, materiais do Muse, comunicação pública.

## Checklist de PR Crítico
- [ ] Branch dedicada (nunca `main`), sem force push
- [ ] Link para Issue `[CONSULTORIA]` / Gate / ADR
- [ ] Evidências reais: `ruff`, `mypy`, `pytest`, `eslint`, `prettier`, `vitest`
- [ ] Comparação numérica antes vs. depois (se afetar cálculo/solver)
- [ ] Riscos e procedimento de rollback documentados
- [ ] Revisão independente vinculada ao SHA do último commit relevante
- [ ] `PROJECT_STATUS.md`, `DECISION_LOG.md` e `docs/knowledge/` atualizados
