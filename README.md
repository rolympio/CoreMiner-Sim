# CoreMiner Sim

![CI](https://github.com/rolympio/CoreMiner-Sim/actions/workflows/ci.yml/badge.svg)

Simulador de processos minerais em regime permanente: núcleo em Python e interface em React/TypeScript. Arquitetura e padrões em [ARCHITECTURE.md](ARCHITECTURE.md).

## Desenvolvimento

Requisitos: [uv](https://docs.astral.sh/uv/), Python 3.12 e Node 26.

```bash
uv sync && npm ci --prefix web          # instala tudo
uv run uvicorn coreminer.api:app        # API em http://127.0.0.1:8000
npm run dev --prefix web                # interface em http://127.0.0.1:5173
```

Verificações:

```bash
uv run ruff check && uv run mypy && uv run pytest
npm run lint --prefix web && npm test --prefix web && npm run build --prefix web
```

## Migração

O protótipo Flutter (`lib/`, `test/`, tag `flutter-prototype-v0.1.0`) fica como referência até os modelos serem portados. Hoje o núcleo Python contém o solver de reciclo, a malha, as correntes, o contrato de plugin, o misturador e o divisor; a interface é um canvas vazio ligado à API.

## Estado da validação

**Não validado com dados industriais reais.** Nenhum resultado de CI deve ser interpretado como validação física do processo.

## Licença

MIT.
