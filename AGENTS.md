# CoreMiner-Sim — Regras Permanentes para Agentes (`AGENTS.md`)

**Repositório:** `rolympio/CoreMiner-Sim` | **Mantenedor:** Ricardo Olympio de Freitas  
**Base de conhecimento curada:** [docs/knowledge/COREMINER_OVERVIEW.md](docs/knowledge/COREMINER_OVERVIEW.md)  
**Governança multi-agente e ADRs:** [docs/governance/GOVERNANCE.md](docs/governance/GOVERNANCE.md) e [docs/adr/README.md](docs/adr/README.md)  
**Skills principais:** `.agents/skills/coreminer-project-expert/SKILL.md`, `coreminer-agent-governance`, `coreminer-consultant-communication`

Estas regras aplicam-se obrigatoriamente a todas as sessões futuras de agentes (Antigravity, Codex, Claude Code, GitHub Copilot, OpenCode ou equivalentes).

---

## 1. Regras Obrigatórias Inegociáveis

1. **Preservar o solver oficial:** nunca criar um segundo solver de balanço de massa ou ponto fixo. Toda simulação (Python API, CLI, REST, MCP, frontend ou agente) deve usar exclusivamente `coreminer.project.simulate` / `solve` / `coreminer.solver.circuit.solve_circuit`.
2. **Não inventar resultados:** jamais estimar ou fabricar saídas de simulação, balanços, $P_{80}$, teores, pressões ou métricas de testes. Execute o código real e reporte valores efetivamente observados.
3. **Não alterar equações sem justificativa científica:** toda mudança em equações de modelos exige referência bibliográfica verificada em `docs/models/`, incremento de `Equipment.version`, revisão do mantenedor e testes independentes.
4. **Não introduzir hipóteses silenciosamente:** toda premissa de engenharia (cinética, carga circulante, geometria, $W_i$, $R_w$) deve declarar explicitamente sua classe de origem (`A–E`) e emitir aviso quando for `D` ou `E`.
5. **Não modificar testes apenas para fazê-los passar:** nunca enfraquecer asserções, alterar `tests/golden_examples.json` ou pular verificações sem causa física/contratual justificada e aprovada.
6. **Não comprometer compatibilidade:** preservar `format_version = 1` de `Project`, contratos Pydantic (`extra="forbid"`, `allow_inf_nan=False`), *entry points* `coreminer.equipment` e paridade `src/coreminer/api.py` ↔ `web/openapi.json` ↔ `web/src/api/schema.d.ts`.
7. **Não alterar licenciamento sem autorização:** nunca editar `LICENSE`, `LICENSING.md`, `COMMERCIAL-LICENSING.md`, `CLA.md`, `TRADEMARK-POLICY.md` ou `docs/licensing/*` sem autorização explícita do mantenedor.
8. **Não utilizar dados industriais confidenciais:** nunca incluir planilhas reais de clientes/mineradoras, teores confidenciais, geometalurgia ou CAPEX/OPEX em código, testes, exemplos, prompts ou documentação.
9. **Não publicar funcionalidades não validadas:** jamais confundir verificação de software/sintética com validação física industrial. Sempre propagar o aviso *"Não validado com dados industriais reais"* enquanto não houver validação *hold-out* em planta.
10. **Preservar a identidade visual oficial:** respeitar tokens oficiais de marca (Petróleo `#0B2535`, Verde Mineral `#008C83`, Cobre `#D97732`, Aço `#607482`, Grafite `#18232C`, fonte **Inter**) e a política de marca (`TRADEMARK-POLICY.md`).
11. **Exigir evidências de execução:** nenhuma entrega pode ser declarada concluída sem evidência real de execução dos comandos de verificação (`ruff`, `mypy`, `pytest`, `vitest`, `eslint`, `prettier` e simulações afetadas).
12. **Manter documentação atualizada:** mudanças em modelos, solver, API ou arquitetura exigem atualização sincronizada de `docs/knowledge/`, `docs/models/`, `web/src/help.ts` e `web/src/icons.tsx`.

---

## 2. Fronteiras Arquiteturais e Segurança

- **Núcleo puro:** nenhum módulo em `src/coreminer/` (exceto `api.py` e `desktop.py`) pode importar `fastapi`, `starlette`, `uvicorn` ou libs de UI.
- **Falha explícita (*fail-fast*):** entradas inválidas ou desbalanço levantam exceção (`ValueError`, `UnitError`, `ConvergenceError`); nunca corrigir silenciosamente.
- **Modelos do usuário (`user_models.py`):** executam `exec()` sem sandbox; **estritamente proibidos** em qualquer serviço REST/MCP exposto em rede ou ambiente multi-tenant.
- **Autonomia encerrada na M10 (`CLAUDE.md`):** solicitar aprovação explícita do mantenedor antes de merge na `main`, alteração de arquitetura, criação de releases ou mudanças em modelos científicos.

---

## 3. Verificações Rápidas Obrigatórias

```powershell
uv run ruff check
uv run ruff format --check
uv run mypy
uv run pytest
Set-Location web; npm run lint; npm test; npm run build
```

Consulte detalhes em `.agents/rules/` e na base permanente `docs/knowledge/`.
