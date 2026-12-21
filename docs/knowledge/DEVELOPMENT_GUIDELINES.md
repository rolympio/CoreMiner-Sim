---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Diretrizes de Desenvolvimento e Governança de Engenharia

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `ARCHITECTURE.md:28-57, 175-195`, `pyproject.toml`, `.github/workflows/ci.yml`, `tests/test_help.py`, `tests/test_icons.py`, `tests/test_licenses.py`, `CLAUDE.md`.

---

## 1. Regras Inegociáveis de Arquitetura e Ciência

1. **Preservar o solver oficial:** nunca criar um segundo solver de balanço de massa ou ponto fixo (em CLI, API, MCP, frontend ou agente de IA). Toda simulação deve passar por `coreminer.project.simulate` / `solve` / `coreminer.solver.circuit.solve_circuit`.
2. **Isolamento do núcleo:** nenhum módulo em `src/coreminer/` (exceto `api.py` e `desktop.py`) pode importar `fastapi`, `starlette`, `uvicorn` ou bibliotecas de UI.
3. **Integridade científica:**
   - Jamais inventar resultados numéricos ou mascarar falhas de convergência.
   - Nunca alterar equações de modelos sem justificativa bibliográfica documentada em `docs/models/` e sem incrementar `Equipment.version`.
   - Nunca introduzir hipóteses silenciosamente; toda suposição de engenharia deve carregar classe de origem `A–E` e aviso explícito.
   - Nunca modificar testes ou `tests/golden_examples.json` apenas para fazê-los passar.
   - Nunca apresentar verificação de software ou *code-to-code* como validação física industrial.
4. **Falha explícita (*fail-fast*):** entradas inválidas, portas desconectadas, NaN/Inf ou desbalanço de massa levantam exceção (`ValueError`, `UnitError`, `ConvergenceError`); nunca corrigir silenciosamente.
5. **Imutabilidade:** `SizeGrid`, `Species`, `Stream` (`solids_tph.setflags(write=False)`) e `EquipmentParams` (`frozen=True`, `extra="forbid"`, `allow_inf_nan=False`) são imutáveis entre camadas.
6. **Licenciamento e marca:** nunca alterar `LICENSE`, `LICENSING.md`, `COMMERCIAL-LICENSING.md`, `CLA.md` ou `TRADEMARK-POLICY.md` sem autorização expressa do mantenedor. Preservar a identidade visual oficial (`#0B2535`, `#008C83`, `#D97732`, fonte Inter).
7. **Confidencialidade:** nunca commitar planilhas, teores, geometalurgia, reservas ou balanços industriais confidenciais em testes, exemplos, prompts ou documentação.

---

## 2. Contrato Obrigatório para Novos Equipamentos / Modelos

Todo novo equipamento em `src/coreminer/equipments/` deve cumprir integralmente:

1. Derivar de `Equipment[Params]` (`src/coreminer/equipment.py`) e registrar *entry point* em `[project.entry-points."coreminer.equipment"]` no `pyproject.toml`.
2. Declarar `type_id` (`<categoria>.<nome>`), `version`, `name`, `inputs`, `outputs`, `Params`, `_calculate` e `example_params(n_classes)`.
3. Em `Params` (`EquipmentParams`): **todo campo** deve declarar `description` e `json_schema_extra={"unit": "..."}`, com limites físicos (`gt`, `ge`, `lt`, `le`).
4. Registrar ícone em `web/src/icons.tsx` (verificado por `tests/test_icons.py`) e textos de ajuda/unidade em `web/src/help.ts` (verificado por `tests/test_help.py`).
5. Entregar: referência bibliográfica com status (`conferida`/`parcial`/`não consultada`) em `docs/models/`, faixa de validade, teste de conservação de massa/água (por espécie e total) e ao menos um caso de referência numérico independente do próprio código.
6. Atualizar `docs/knowledge/EQUIPMENT_CATALOG.md`, `SCIENTIFIC_MODELS.md` e `MATHEMATICAL_EQUATIONS.md`.

---

## 3. Verificações Obrigatórias Antes de Qualquer Merge (CI Verde)

```powershell
# Backend Python (em d:\Projetos\CoreMiner-Sim)
uv run ruff check
uv run ruff format --check
uv run mypy
uv run pytest

# Contrato OpenAPI (sempre que mudar src/coreminer/api.py ou schemas)
uv run python scripts/export_openapi.py
npm run gen:api --prefix web

# Frontend Web (executar a partir de web/ no Windows para evitar case mismatch no Vitest)
Set-Location web
npm run lint
npm test
npm run build
```

*(Nota Windows: no PowerShell, manter a letra do drive com maiúscula consistente `D:\Projetos\CoreMiner-Sim\web` ao invocar Vitest v5, pois `--prefix d:/...` em minúscula causa erro de resolução de runner.)*

---

## 4. Governança Documental Anti-Drift

- Documentos em `docs/knowledge/` carregam frontmatter obrigatório (`status`, `audit_date`, `reference_commit`, `package_version`).
- Não indexar `docs/analysis/` (snapshots históricos) nem minutas (`docs/superpowers/`) como fonte de verdade de agentes de IA.
- Toda mudança em API, equipamentos, solver ou segurança exige atualização sincronizada de `docs/knowledge/` e verificação das skills em `.agents/skills/`.
- O mantenedor encerrou a autonomia automática na etapa M10 (`CLAUDE.md:11`): alterações de escopo, arquitetura, licença ou modelo científico exigem confirmação explícita antes de merge/release.
