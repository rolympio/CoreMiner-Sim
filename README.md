# CoreMiner Sim

![CI](https://github.com/rolympio/CoreMiner-Sim/actions/workflows/ci.yml/badge.svg)

Simulador de processos minerais em regime permanente: núcleo em Python e interface em React/TypeScript. Arquitetura e padrões em [ARCHITECTURE.md](ARCHITECTURE.md).

## ⬇️ Baixar e instalar no Windows

> ### **[➜ Baixar o instalador (última versão)](https://github.com/rolympio/CoreMiner-Sim/releases/latest)**
> Na página que abrir, role até **Assets** e clique em **`CoreMinerSim-Setup-<versão>.exe`**.

> ### **[📖 Manual e videoaulas (Central de Ajuda)](https://rolympio.github.io/CoreMiner-Sim/)**
> 14 aulas curtas em vídeo, com texto, glossário e exemplos, da primeira simulação à pelotização e à importação de planilhas Excel.
>
> As aulas também estão no [canal do YouTube](https://www.youtube.com/@rolympio1/playlists), em playlists.

**Passo a passo**

1. **Baixe** o arquivo `CoreMinerSim-Setup-<versão>.exe` pelo link acima (seção *Assets* da página da versão).
2. **Execute** o arquivo baixado. Não precisa de administrador. Siga o assistente: ele cria o atalho no menu Iniciar e, se você marcar, na área de trabalho.
3. **Abra o CoreMiner Sim** pelo atalho. Ele abre numa janela própria, sem janela de comandos e sem navegador; para encerrar, feche a janela. Se algo der errado, o motivo aparece numa caixa de diálogo e fica registrado em `%LOCALAPPDATA%\CoreMiner-Sim\coreminer.log`.

**O Windows avisou "O Windows protegeu o computador"?** O instalador ainda não é assinado digitalmente, então o SmartScreen pode bloquear a primeira execução. Clique em **Mais informações** e depois em **Executar assim mesmo**. Se o antivírus bloquear, libere o arquivo manualmente.

Python, Node e as bibliotecas já vão dentro do instalador e o programa funciona sem internet.

**Não quer instalar?** Rode direto do código-fonte (veja [Desenvolvimento](#desenvolvimento)).

## Planta Virtual (OPC UA + OPC DA)

Aba **Virtual Plant / Simulação Dinâmica**: o circuito aberto evolui no tempo e é publicado como servidor OPC UA e OPC DA nativos (laboratório local; **PLANTA VIRTUAL / SIMULADO**, não validado com dados industriais reais). Manual: [docs/virtual_plant/MANUAL.md](docs/virtual_plant/MANUAL.md) · exercícios: [EXERCICIOS.md](docs/virtual_plant/EXERCICIOS.md) · decisão: [ADR-004](docs/adr/ADR-004-virtual-plant-dual-opc.md).

## Desenvolvimento

Requisitos: [uv](https://docs.astral.sh/uv/), Python 3.12 e Node 26.

```bash
uv sync && npm ci --prefix web          # instala tudo
uv run uvicorn coreminer.api:app        # API em http://127.0.0.1:8000
npm run dev --prefix web                # interface em http://127.0.0.1:5173
```

**Publicar uma versão (mantenedores):** `git tag v0.1.0 && git push origin v0.1.0` gera o instalador e cria a Release. *Run workflow* em Actions só gera o arquivo para teste, sem publicar.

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

AGPL-3.0-only for the Community edition, with alternative commercial licensing by separate agreement. Prior MIT grants remain valid. See [LICENSING.md](LICENSING.md) and [legacy MIT notice](docs/licensing/LEGACY-MIT.md).
