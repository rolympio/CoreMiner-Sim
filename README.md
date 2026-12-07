# CoreMiner Sim

![CI](https://github.com/rolympio/CoreMiner-Sim/actions/workflows/ci.yml/badge.svg)

Simulador de processos minerais em regime permanente: núcleo em Python e interface em React/TypeScript. Arquitetura e padrões em [ARCHITECTURE.md](ARCHITECTURE.md).

## Usar no Windows (sem instalar nada)

1. Baixe o artefato `CoreMinerSim-windows` na execução mais recente da aba *Actions* (branch `main`) e extraia a pasta.
2. Execute `CoreMinerSim.exe`. O navegador abre em `http://127.0.0.1:8000`; feche a janela preta para encerrar.

Funciona sem internet. O executável **não é assinado**: o Windows ou o antivírus podem exigir liberação.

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

## O que existe hoje

Núcleo: moinho de bolas (PBM), hidrociclones (curva de partição e Plitt), misturador, divisor, solver de circuito com reciclos e ajuste dos fatores de Plitt. A interface permite montar o fluxograma, editar parâmetros e alimentações, simular, ver a tabela de correntes e as curvas granulométricas, e abrir ou salvar o projeto.

O protótipo Flutter foi removido; está na tag `flutter-prototype-v0.1.0`.

## Estado da validação

**Não validado com dados industriais reais.** Nenhum resultado de CI deve ser interpretado como validação física do processo.

## Licença

MIT.
