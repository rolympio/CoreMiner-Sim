# Arquitetura do CoreMiner Sim

## Visão geral

Linhas contínuas existem hoje; tracejadas são planejadas.

```mermaid
flowchart LR
  subgraph Navegador
    UI[React + React Flow]
  end
  subgraph Local["Máquina local (127.0.0.1)"]
    API[FastAPI]
    SOLVER[coreminer.solver]
    CORE[Correntes e contrato de equipamento]
    PLUG[Plugins: moagem, beneficiamento, pelotização]
    FILES[(Projeto .json)]
    DATA[(CSV / Excel / OPC UA)]
  end
  UI -- "HTTP, tipos gerados do OpenAPI" --> API
  API --> SOLVER
  SOLVER --> CORE
  PLUG --> CORE
  UI -- abre e salva --> FILES
  API -.-> DATA
```

## Regras de dependência

- O núcleo (`coreminer`, exceto `api.py`) não importa FastAPI nem nada de interface.
- `api.py` só traduz HTTP para chamadas do núcleo. Nenhum cálculo ali.
- A interface não calcula processo; só edita o modelo e mostra resultados.
- Um plugin depende do núcleo, nunca de outro plugin.

## Ferramentas

| Ferramenta | Para quê |
|---|---|
| uv | Ambiente e lockfile Python |
| NumPy | Vetores de correntes e solver |
| SciPy | Calibração por mínimos quadrados |
| Pydantic | Validação de entradas e contrato da API |
| FastAPI + Uvicorn | API local com OpenAPI automático |
| Ruff (com regras `S`, do Bandit) | Lint, formatação e segurança estática |
| mypy estrito | Tipagem (o type check do Pylance fica desligado para não duplicar) |
| pytest, pytest-cov | Testes |
| pip-audit, npm audit | Vulnerabilidades em dependências |
| React + TypeScript estrito + Vite | Interface |
| React Flow (`@xyflow/react`) | Editor de fluxograma |
| openapi-typescript + openapi-fetch | Tipos e cliente gerados; evita divergência entre Python e TS |
| lucide-react, CSS custom properties | Ícones e design tokens (`web/src/tokens.css`) |
| ESLint (typescript-eslint, jsx-a11y, react-hooks), Prettier | Qualidade e acessibilidade |
| Vitest, Testing Library | Testes da interface |
| PyInstaller | Pacote Windows offline |
| GitHub Actions, Mermaid | CI e diagramas |

Versões presas por compatibilidade: TypeScript 5.9 (exigência do openapi-typescript) e ESLint 9 (exigência do jsx-a11y). O ESLint 9 está sem suporte; subir quando o plugin aceitar o 10.

### Deixado de fora

| Item | Motivo | Quando reconsiderar |
|---|---|---|
| ORM e banco | Projetos são arquivos JSON | Histórico de cenários ou multiusuário |
| Autenticação | API local, um usuário, só `127.0.0.1` | **Antes** de expor em rede |
| Docker | Alvo é Windows offline | Implantação em servidor |
| Zod | Pydantic valida; tipos vêm do OpenAPI | Validação de formulário no cliente |
| Tailwind, gerenciador de estado | CSS tokens e estado do React bastam | M4, se o editor exigir |
| Biblioteca de gráficos | Nenhum uso ainda | M4 (PSD) |
| Tauri | O navegador basta | Se uma janela nativa fizer falta |
| Instalador (MSI) | Pasta portátil basta e não exige administrador | Exigência de TI do cliente |

## Núcleo (M1)

- `coreminer.sizing.SizeGrid`: aberturas de peneira.
- `coreminer.stream.Stream`: sólidos por classe **e por espécie** (cada uma com densidade) mais água; imutável.
- `coreminer.equipment.Equipment`: contrato abaixo. Nativos em `coreminer.equipments`.

## Modelos e solver (M2)

- `grinding.ball_mill_pbm`: misturador perfeito, mesma cinética para todas as espécies; não prevê potência.
- `grinding.partition_cyclone` e `grinding.plitt_cyclone`: uma curva de partição para todas as espécies. Plitt segue a forma publicada pelo [SysCAD](https://help.syscad.net/Cyclone); a água ao underflow é aproximada por Rv. O artigo original de 1976 não foi consultado.
- `coreminer.solver.circuit`: sequencial modular, corte por busca em profundidade, Wegstein; recusa balanço global que não fecha.
- `coreminer.calibration`: F1 a F3 de Plitt (e F4 quando a pressão medida é informada) por mínimos quadrados sem pesos, para ciclone individual ou bateria.

A queda de pressão é calculada a partir da vazão (descarga livre); ajuste `pressure_factor` pela razão entre a pressão medida e a prevista. Limitações do Plitt: o equipamento individual é um único ciclone (para vários, use a bateria); viscosidade da polpa não considerada.

Ainda fora do modelo: classificação por densidade, liberação mineral, temperatura, gás e composição química. Beneficiamento e pelotização vão exigir essas extensões.

## Projeto e API (M3)

- `coreminer.project.Project`: arquivo JSON (`format_version` 1) com malha, espécies, equipamentos, conexões e alimentações. O servidor não grava arquivos; abrir e salvar é papel do navegador.
- `POST /api/simulate` devolve as correntes com % sólidos, densidade, P80 e passante; erros apontam o equipamento.
- Cada equipamento oferece `example_params` (demonstrativos, não calibrados).

## Modelos do usuário

- `coreminer.user_models` transforma cada `.py` da pasta `modelos` em um `Equipment` (`usuario.<arquivo>`); guia em [docs/modelos_proprios.md](docs/modelos_proprios.md).
- O código só entra copiado para a pasta: a API e o arquivo de projeto não o transportam.
- Balanço por espécie e água conferido a cada chamada, só nesses modelos.

## Interface (M4)

- O estado do editor (React Flow) vira `Project` só na hora de simular ou salvar (`web/src/model.ts`).
- Formulários de parâmetros são gerados do JSON Schema de cada equipamento.
- Ícones em `web/src/icons.tsx` (um por tipo; um teste falha se faltar). Plugins usam o ícone genérico. Cada equipamento pode ser renomeado, duplicado, excluído e restaurado.
- Gráfico PSD em SVG próprio, com eixo logarítmico; a tabela é a alternativa acessível.
- Desfazer/refazer (Ctrl+Z, Ctrl+Y), cenários comparados na sessão (não vão para o arquivo) e granulometria medida sobreposta, salva em `measurements`.

## Pacote Windows (M5)

- `coreminer.desktop` serve a interface compilada e a API só em `127.0.0.1`; PyInstaller gera uma pasta (`coreminer.spec`).
- O CI monta o pacote em Windows, roda `scripts/smoke_exe.py` e publica o artefato.
- Plugins no executável: `uv pip install --target CoreMinerSim/plugins --no-deps <pacote>` (Python 3.12; dependências além das já embutidas precisam ir junto).
- `scripts/third_party_licenses.py` grava `THIRD_PARTY_LICENSES.txt` no pacote e falha se faltar o texto de algum componente. Não substitui revisão jurídica.
- Pendência antes de distribuir a terceiros: assinatura de código.

## Planilhas (M6)

- Exporta em `.xlsx` (abas `Resumo e Avisos`, `Correntes`, `Passante (%)`, `Indicadores por Equipamento` e `Parâmetros` com versão/SHA-256) ou CSV (`;` e vírgula decimal com seções correspondentes).
- Importa a alimentação de CSV/Excel: cabeçalho com os nomes das espécies, uma linha por classe, em t/h. Limite de 2 MB; `defusedxml` protege a leitura do XML.

## Calibração (M8)

- `POST /api/calibrate/plitt` ajusta F1 a F3 (e F4 com pressão medida opcional) usando a passante medida no underflow e a fração de água medida; funciona tanto para o ciclone Plitt individual quanto para a bateria de ciclones (dividindo a vazão pelo número de unidades em paralelo).
- Os fatores só são identificáveis com o ciclone em faixa plausível. Para vazões de planta, use a bateria de ciclones e confira os avisos de pressão e *roping*.
- Usa a alimentação calculada pelo modelo atual: em circuito fechado, simule de novo e compare.
- **Validação com dados de planta ainda não foi feita**: só há recuperação de fatores em dados sintéticos.

## Beneficiamento (M9)

- `beneficiation.species_split`: balanço de dois produtos com recuperação declarada por espécie. Não prevê desempenho; modelos preditivos (magnético, flotação, peneira) dependem de escolha de engenharia.
- Com duas ou mais espécies, tabela e planilha mostram o teor de cada uma nos sólidos.

## Pelotamento (M10)

- `pelletizing.balling_disc`: descarga com distribuição Rosin-Rammler declarada; não prevê crescimento nem efeito de umidade ou aglomerante.
- `pelletizing.roller_screen`: dois cortes (mesma forma de curva do ciclone); umidade igual nos três produtos.
- Nas pelotas, `% sólidos` é 100 menos a umidade em base úmida; a "densidade da polpa" ignora a porosidade e não representa a densidade aparente.
- Queima (grelha) fica fora: exige gás e temperatura nas correntes.

## Minério de ferro

Equações, hipóteses e a situação de cada fonte (conferida, parcial ou não consultada) estão em [docs/models](docs/models/README.md); em caso de diferença, vale aquele texto.

| Equipamento | Modelo | Hipóteses e limites | Referência |
|---|---|---|---|
| `comminution.whiten_crusher` | Whiten, P=(I−C)(I−BC)⁻¹F, quebra em dois termos (ver a ressalva sobre o nome em [britagem](docs/models/britagem.md)) | K1, K2, φ, γ, β vêm de ajuste; sem previsão de capacidade ou potência | [MetDynamics](https://wiki.metdynamics.com.au/view/Crusher_(Whiten)), [SysCAD](https://help.syscad.net/Crusher_2_Model_Theory) |
| `classification.screen` | Curva de partição exponencial com desvio de água | Não calcula área nem eficiência a partir da carga | mesma forma do ciclone |
| `concentration.gravity` | Tromp logística por densidade (Ep) | Independe do tamanho; sem partículas mistas | [Curva de Tromp](https://www.911metallurgist.com/blog/tromp-curve-example-partition-curve/) |
| `concentration.flotation` | 1ª ordem, N misturadores perfeitos, arraste proporcional à água | Uma constante por espécie; sem classes de flotabilidade, ar ou reagentes | não confirmada ([detalhe](docs/models/concentracao.md)) |
| `dewatering.thickener` | Balanço com recuperação e % de sólidos alvo | Não dimensiona área ou ciclo de filtro | — |

| `comminution.hpgr` | Zona de compressão e bordas como britadores de Whiten; capacidade = 3600·L·s·U·ρ | A energia específica não altera a granulometria | capacidade e ṁ: [Pamparana et al., 2022](https://mdpi.com/2075-163X/12/11/1377); o uso de britadores de Whiten por zona é suposição deste projeto |
| `grinding.vertical_mill` | Bond: P80 pela energia aplicada, produto Rosin-Rammler | Fator de energia e uniformidade são informados | equação de Bond; fatores próximos de 0,65 para Vertimill não estão confirmados ([detalhe](docs/models/moagem.md)) |
| `concentration.magnetic` | Recuperação declarada por espécie | Não prevê campo, vazão ou tamanho | — |

**Blocos em paralelo** (bateria de ciclones, espirais, peneiras, magnéticos, linhas de flotação): alimentação dividida igualmente por N, o modelo individual é aplicado e as saídas multiplicadas. No Plitt, vazão por ciclone vale também para a nitidez (o SysCAD se contradiz sobre a vazão nesse termo).

Equipamentos publicam `indicators()` (pressão, potência, capacidade, carga por unidade), mostrados nos resultados.

Teores de Fe e SiO₂ são atributos das espécies e servem só aos relatórios. Separação magnética continua pelo separador por recuperação. Fora: SAG/AG, moinho de barras, jigue, meio denso, separador de ar, liberação mineral.

## Edição de equipamentos

- **Portas variáveis:** um parâmetro com `port_side` define as entradas ou saídas (`port_names` + contagem, ou a própria lista de nomes). A classe redefine `inputs`/`outputs` no `__init__`.
- **Aparência** (`appearance`: ícone, cor, inversão) é salva no projeto e não afeta o cálculo.
- **Equipamentos próprios:** `custom.separator` (saídas nomeadas, distribuição declarada) e modelos guardados em "Meus equipamentos" (armazenamento local do navegador; não vão no arquivo do projeto, mas os blocos criados sim). Um modelo matemático novo ainda exige plugin Python.
- **Flotação:** com `cell_volume_m3` > 0, a residência vem do volume e da vazão de entrada do banco (a mesma para todas as células), então o número de linhas altera a recuperação.

## Painel de propriedades

- Nome, explicação e unidade de cada parâmetro ficam em `web/src/help.ts` (um teste falha se faltar). Listas e matrizes são tabelas rotuladas por faixa de tamanho, mineral ou saída.
- Tamanhos são sempre gravados em µm. Em projetos com equipamentos `pelletizing.*`, tela e planilhas mostram cm (`web/src/size.ts`).

## Contrato de plugin

- Cada pacote registra suas classes no grupo de *entry points* `coreminer.equipment`.
- A classe deriva de `Equipment` e declara `type_id`, `version`, `name`, `inputs`, `outputs`, `Params` e `_calculate`.
- `Params` deriva de `EquipmentParams`; cada campo traz `description` e `unit` (o carregador recusa o plugin sem eles) e faixa quando aplicável. A interface (M4) gera o formulário a partir do JSON Schema.
- Plugin é código com acesso total à máquina: instalar apenas pacotes confiáveis.

## Convenção granulométrica

- A malha guarda **aberturas de peneira** em µm, decrescentes; o fundo é classe explícita (n aberturas, n+1 classes).
- Tamanho representativo: média geométrica dos limites. Topo e fundo repetem a razão da peneira vizinha (é uma convenção, não uma medição).
- Passante acumulada e P80 usam as aberturas, com interpolação em log(d) e sem extrapolação.

## Padrões de código

- Código e identificadores em inglês; textos para o usuário e documentação em português.
- Unidade no nome quando houver dimensão: `solids_tph`, `d50c_um`, `pressure_kpa`.
- Entradas inválidas levantam exceção; nunca corrigir em silêncio.
- Dados imutáveis entre camadas.
- Todo modelo novo traz: fonte bibliográfica, faixa de validade, teste de balanço de massa e um caso de referência independente do próprio código.
- Mudou a API? `npm run gen:api --prefix web` e versione `openapi.json` e `schema.d.ts`.
