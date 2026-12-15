# CCDS: arquitetura da Etapa 1 (projeto inverso de moagem)

Escopo: um circuito fechado de moagem (moinho de bolas, caixa de bomba, bateria de hidrociclones e reciclo do underflow). Dado a alimentação, o Wi de Bond e o P80 alvo, o projeto devolve o moinho e a bateria de ciclones dimensionados, confirmados pelo solver que já existe. Equações e fontes estão em [CCDS_SCIENTIFIC_REQUIREMENTS.md](CCDS_SCIENTIFIC_REQUIREMENTS.md) e [models/projeto_inverso.md](models/projeto_inverso.md).

## Regras mantidas

- O núcleo (`coreminer`, exceto `api.py`) não importa FastAPI. Todo cálculo fica no núcleo; a API só traduz HTTP e a interface só edita e mostra.
- Nenhum motor paralelo: cada ponto avaliado e o resultado final vêm de `coreminer.project.simulate`.
- Nenhuma dependência nova (só NumPy e SciPy, que já estavam no projeto). Funciona offline.

## Módulos de `src/coreminer/design/`

| Módulo | Responsabilidade |
|---|---|
| `schema.py` | `DesignRequest` (entrada validada: malha, espécies, alimentação, Wi com origem A a E, P80 alvo, tolerância, limite de potência, semente, método de busca, limite de carga circulante, limite de simulações da confirmação) e `DesignResult` (status, moinho, ciclones, projeto, P80, carga circulante, energia, verificação de Bond, diagnóstico, dados faltantes, premissas, configuração da busca). Limites de tamanho iguais aos de `Project` (100 aberturas, 50 espécies). |
| `energy.py` | Energia específica de Bond (verificação independente) e F80 da alimentação. |
| `mill.py` | Potência do moinho de bolas (Austin 1990, Eq. 6) e `size_mill`: diâmetro, comprimento e número de moinhos para uma potência. |
| `cyclone.py` | `size_cyclone_battery`: número e diâmetro dos hidrociclones Plitt para um corte d50c alvo dentro de uma faixa de pressão. |
| `circuit.py` | Monta o `Project` do circuito (moinho `grinding.ball_mill_hf`, caixa com água de diluição, ciclone de partição ou bateria Plitt, reciclo). |
| `search.py` | Os cinco métodos de busca global (`differential_evolution`, `direct`, `shgo`, `dual_annealing`, `bayesian`) com o mesmo orçamento nominal de avaliações. |
| `optimize.py` | `design_grinding`: busca, refino, confirmação com Plitt, montagem do resultado. Contém as faixas e restrições de projeto (origem D). |
| `diagnose.py` | Texto do diagnóstico de inviabilidade por motivo (`Reason`): malha, potência, convergência, ciclone, especificação, orçamento da busca, limite da confirmação. |
| `completeness.py` | Dados faltantes (com a classe de necessidade) e premissas assumidas, a partir das origens informadas. |
| `memory.py` | Memória de cálculo: versão, commit e estado do git, solver, tolerâncias, semente, equações e referências. |

## Fluxo de um projeto

1. **Requisição.** `DesignRequest` valida a entrada. As verificações do modelo (forma da alimentação, valores não finitos, listas acima dos limites) dão mensagem em português; erros de tipo e de faixa de cada campo (por exemplo P80 alvo ≤ 0 ou método desconhecido) usam o texto padrão do pydantic, em inglês.
2. **Recusas imediatas.** Se o F80 não for mensurável, ou se o P80 alvo estiver abaixo da menor abertura, o resultado é `infeasible` com diagnóstico, sem simular. Se a alimentação já for mais fina que o alvo, o resultado é `no_grinding_needed`.
3. **Busca.** O método escolhido varia três variáveis: potência do moinho, corte d50c do ciclone de partição e % de sólidos na alimentação do ciclone. Cada avaliação simula o circuito com o **ciclone de partição**. Pontos que não convergem, que violam o resíduo de massa ou que passam do limite de carga circulante são descartados com o motivo. O objetivo é a energia específica, com o P80 dentro da tolerância como restrição dura (penalidade só guia a busca).
4. **Refino.** Com o corte fixo, `brentq` ajusta a potência para levar o P80 ao alvo.
5. **Confirmação com Plitt.** Os pontos viáveis, do mais barato ao mais caro, são reconfirmados trocando o ciclone de partição por uma **bateria Plitt dimensionada** (`size_cyclone_battery`) e re-simulando. O corte alvo é corrigido até o P80 ficar na tolerância e a pressão na faixa de 50 a 150 kPa. O primeiro que passa é o resultado. O número de simulações dessa etapa tem limite (`max_confirm_simulations`, padrão 120).
6. **Resultado.** `DesignResult` traz o projeto final (já com a bateria Plitt), o moinho (`size_mill`), a carga circulante, a energia, a verificação de Bond, as premissas (`experimental`) e os dados faltantes. Sem ponto confirmado, o resultado é `infeasible` com o motivo e o que poderia ser relaxado.
7. **Memória.** `calc_memory` junta a requisição inteira (`memory["request"]`, que `DesignRequest.model_validate` refaz) e o resultado num JSON reproduzível; o botão Copiar da interface copia essa memória.

## API e interface

- `POST /api/design/grinding` (`src/coreminer/api.py`) recebe `DesignRequest` e devolve `DesignResult` mais `memory`. Requisição inválida volta com 422. Projeto inviável ou sem necessidade de moagem volta com 200, `project` nulo e o motivo em `status` e `diagnosis`. Tipos TypeScript gerados do OpenAPI (`web/src/api/schema.d.ts`).
- Aba "Circuit Design & Optimization" (`web/src/DesignStudio.tsx`): edita a requisição, mostra o resultado, as premissas e os dados faltantes. "Abrir na simulação" leva o projeto à aba de simulação sem simular; Ctrl+Z na aba de simulação desfaz.

## Onde ficam as hipóteses de origem D

- `optimize.py`: faixas de busca (`SPECIFIC_ENERGY_RANGE_KWH_T`, em kWh/t vezes a alimentação nova, sem o Wi; `D50C_RANGE_TARGET`, `CYCLONE_FEED_SOLIDS_PERCENT`), faixa de pressão (`PRESSURE_BAND_KPA`), tolerância do resíduo de massa (`MIN_GLOBAL_RESIDUAL_TPH`, `RESIDUAL_RELATIVE`), constantes numéricas da confirmação, texto de `experimental_notes`.
- `schema.py`: limite padrão de carga circulante de 400 % (`MAX_CIRCULATING_LOAD_PERCENT`) e teto do Wi de 100 kWh/t (`MAX_BOND_WI_KWH_T`, só contra erro de digitação).
- `cyclone.py`: proporções geométricas Di/Dc, Do/Dc, Du/Dc, h/Dc, faixa de diâmetros e número máximo de unidades.
- `mill.py`: densidade das bolas, L/D, enchimento, fração da velocidade crítica, diâmetro máximo (texto em `mill.EXPERIMENTAL`).
- Cinética do moinho Herbst-Fuerstenau e ciclone de partição: parâmetros de exemplo do simulador, não calibrados.

Todas aparecem em `DesignResult.experimental` e na memória de cálculo.

## Testes

- Unitários e de integração: `tests/test_design_*.py` e `tests/test_api_design.py`.
- Benchmarks sintéticos dos critérios de aceitação: `tests/test_design_benchmarks.py`.
- Testes lentos (orçamento padrão da busca) têm `@pytest.mark.slow` e ficam fora da execução padrão (`addopts -m "not slow"` em `pyproject.toml`). Para rodá-los:

      uv run pytest -m slow -q --no-cov

## Limites conhecidos

- Uma única topologia: moinho de bolas em circuito fechado com hidrociclones. Sem britagem, sem moinho SAG, sem concentração.
- Regime permanente apenas.
- Nenhuma validação com dados de planta; os modelos são marcados como experimentais.
- O orçamento da busca (`popsize`, `maxiter`) é fixo pela API em 624 avaliações; só muda chamando `design_grinding` diretamente.
- A chamada da API é síncrona: sem cancelamento e sem indicação de progresso. Leva de segundos a minutos conforme o método.
