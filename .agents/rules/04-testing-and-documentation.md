---
description: Padrões de testes, evidências obrigatórias de execução e governança documental anti-drift.
---

# Regra 04 — Testes, Evidências e Documentação

1. **Nunca enfraquecer testes:** proibido modificar asserções, tolerâncias ou `tests/golden_examples.json` apenas para fazer o CI passar.
2. **Evidências obrigatórias:** toda alteração de código exige execução real e relato fiel da saída de `ruff check`, `ruff format --check`, `mypy`, `pytest` e (se afetar `web/`) `npm run lint`, `npm test`, `npm run build`.
3. **Sem publicação não validada:** não habilitar ou divulgar recursos experimentais sem rótulo explícito de maturidade e aprovação do mantenedor.
4. **Documentação sincronizada:** qualquer novo equipamento, endpoint, parâmetro ou correção de defeito exige atualização simultânea de `docs/knowledge/`, `docs/models/`, `web/src/help.ts` (travado por `test_help.py`) e `web/src/icons.tsx` (travado por `test_icons.py`).
5. **Separação de branches e preservação:** nunca sobrescrever trabalho local nem usar comandos destrutivos (`reset --hard`, `push --force`).
