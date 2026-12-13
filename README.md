# CoreMiner Sim

![CI](https://github.com/rolympio/CoreMiner-Sim/actions/workflows/ci.yml/badge.svg)

Simulador de processos minerais em regime permanente: núcleo em Python e interface em React/TypeScript. Arquitetura e padrões em [ARCHITECTURE.md](ARCHITECTURE.md).

## Instalar no Windows (sem instalar mais nada)

1. Baixe `CoreMinerSim-Setup-<versão>.exe` em [Releases](https://github.com/rolympio/CoreMiner-Sim/releases/latest).
2. Execute-o (não precisa de administrador) e siga o assistente. Ele cria os atalhos no menu Iniciar e, se você quiser, na área de trabalho.
3. Abra o CoreMiner-Sim: o navegador abre em `http://127.0.0.1:8000`; feche a janela preta para encerrar.

Python, Node e as bibliotecas já vão dentro do instalador, e funciona sem internet. O instalador **não é assinado**: o Windows (SmartScreen) ou o antivírus podem exigir liberação.

Para gerar uma versão: `git tag v0.1.0 && git push origin v0.1.0` (ou *Run workflow* em Actions, para só testar).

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

## Como usar

1. O programa abre com um circuito de moagem fechado demonstrativo. Clique em **Simular**.
2. Clique em um equipamento para editar parâmetros, alimentações e dados medidos. Clique no fundo para editar malha de peneiras e espécies.
3. **+** na lateral acrescenta equipamentos; arraste de uma porta a outra para ligar; Delete remove.
4. Alimentação: digite, cole do Excel ou importe CSV/Excel (cabeçalho com o nome de cada espécie, uma linha por classe, em t/h).
5. **Guardar cenário** compara simulações; **Excel** e **CSV** exportam; **Salvar** e **Abrir** usam o arquivo de projeto `.json`.
6. No painel de cada bloco dá para mudar ícone, cor e lado das portas, o número de entradas do misturador e guardar o bloco em **Meus equipamentos**. O **Equipamento personalizado** aceita saídas com os nomes que você quiser.
7. Calibração do Plitt: informe a passante medida no underflow, selecione o ciclone e use **Calibrar**.

Equipamentos: misturador, divisor, moinho de bolas (PBM), hidrociclone (curva de partição ou Plitt) separador por recuperação de espécie, disco de pelotamento, peneira de rolos, britador (Whiten), peneira vibratória, HPGR, moinho vertical, espiral, separador magnético, flotação (célula ou banco), espessador/filtro e blocos em paralelo (bateria de ciclones, espirais etc.). A lista **Abrir exemplo** traz moagem, minério de ferro e pelotamento.

### Limites conhecidos

- Os valores iniciais dos equipamentos são demonstrativos, não calibrados.
- O hidrociclone Plitt individual representa **um** ciclone: para vazões de planta use a **bateria** e confira a pressão nos indicadores.
- O pelotamento usa distribuição declarada (não prevê crescimento) e não há queima.
- Não há OPC UA.

O protótipo Flutter anterior está na tag `flutter-prototype-v0.1.0`.

## Estado da validação

**Não validado com dados industriais reais.** Nenhum resultado de CI deve ser interpretado como validação física do processo.

## Licença

MIT.
