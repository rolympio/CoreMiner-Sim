# CCDS: progresso

Atualizado em 2026-12-15, branch `feature/circuit-design-studio` (base `main` c9b92be). Arquitetura em [CCDS_ARCHITECTURE.md](CCDS_ARCHITECTURE.md); modelos, fontes e limites em [CCDS_SCIENTIFIC_REQUIREMENTS.md](CCDS_SCIENTIFIC_REQUIREMENTS.md).

## Concluído (Etapa 1, implementado e testado; nada validado em planta)

- Auditoria de base (`docs/CCDS_BASELINE_AUDIT.md`).
- Pacote `coreminer.design`: requisição e resultado com origem A a E; energia de Bond; potência e geometria do moinho (Austin 1990, Eq. 6); bateria de hidrociclones Plitt; montagem do circuito; busca com o simulador no laço e cinco métodos; confirmação com a bateria Plitt; diagnóstico de inviabilidade; dados faltantes; memória de cálculo.
- Limite de carga circulante configurável (padrão 400 %, origem D) e método de busca escolhido pelo usuário (pedidos do dono em 2026-12-14).
- `POST /api/design/grinding` e a aba "Circuit Design & Optimization" na interface, com "Abrir na simulação".
- Benchmarks sintéticos dos critérios de aceitação 1 a 7 (`tests/test_design_benchmarks.py`).
- Limites de tamanho da requisição iguais aos de `Project` (100 aberturas, 50 espécies), com mensagem em português.

### Critérios de aceitação do spec

| # | Critério | Situação |
|---|---|---|
| 1 | P80 alvo atingido na simulação | Atendido no caso sintético (150,4 µm para 150 µm, tolerância 2 %). |
| 2 | Potência confere com Bond à mão | **Parcial.** A potência do moinho confere com o cálculo manual da Eq. (6) de Austin (1415,75 kW) e com três moinhos publicados (−0,9 % a −9,3 %). A energia de Bond confere com o cálculo manual (10,8 e 6,003 kWh/t). A energia do projeto vem do modelo HF e ficou 1,77 vezes a de Bond (faixa de sanidade 0,5 a 2,0). |
| 3 | Inviabilidade com diagnóstico | Atendido (malha, potência, convergência, ciclone, especificação, orçamento, limite da confirmação). |
| 4 | Dados incompletos listados com origem | Atendido (Wi de origem D/E "indispensável" e resultado preliminar; B/C "desejável"). |
| 5 | Reprodutibilidade | Atendido: mesma entrada e semente dão resultado idêntico; `direct` e `shgo` ignoram a semente. |
| 6 | Conservação de massa e de água | Atendido no projeto final (resíduo global de massa dentro da tolerância, água que entra = água que sai). |
| 7 | Exportado abre e simula igual | Atendido pelo núcleo e pela API (`/api/design/grinding` → `/api/simulate`). |
| 8 | Testes antigos e CI | Suíte local verde (abaixo). CI do PR ainda não rodado. |

## Pendente

- Validação com dados de planta (nenhuma feita).
- Etapa 2: síntese de topologias e concentração (flotação, magnética, gravítica).
- Etapa 3: catálogo comercial verificável e custos (CAPEX/OPEX).
- Etapa 4: IA (AI Engineer, base de conhecimento, modelos substitutos, active learning).
- Etapa 5: Academy (exemplos, manual, vídeos, livro).
- PR da Etapa 1 e revisão do dono (sem merge sem autorização).

## Decisões

- Tolerâncias: P80 dentro de 2 % (ajustável na requisição, `p80_tolerance`); resíduo global de massa ≤ max(1e-6 t/h; 1e-8 × (sólidos + água) da alimentação nova), constante do programa (hipótese, origem D; o solver usa 1e-9 da alimentação no próprio teste de fechamento). A 100 t/h a 70 % de sólidos dá 1,43e-6 t/h; a 10000 t/h, 1,43e-4 t/h. Pontos descartados pelo resíduo são contados à parte e, quando são a maioria, o diagnóstico é `mass_residual`.
- Busca com ciclone de partição e confirmação com bateria Plitt re-simulada; nenhum resultado sem simulação convergida.
- Potência do moinho pela Eq. (6) de Austin (1990), com a forma por tonelada de bolas como verificação cruzada.
- Sem dependência nova; a busca bayesiana é implementação própria sobre NumPy/SciPy.
- Testes com o orçamento padrão da busca marcados `slow`, fora da execução padrão.

## Referências verificadas (lidas)

- Austin (1990), *Minerals & Metallurgical Processing*, p. 58, Eq. (6).
- Rogers, Austin & Brame (1986), *Minerals and Metallurgical Processing*, Tabela 1.
- Arbiter & Harris (1984), *Minerals and Metallurgical Processing*, Tabela 6.
- Secundárias: AusIMM MILLCALCv2a (2004), pp. 15–16; Soares & Almeida (Metso), eq. 4.
- Não lidas: Mular & Jergensen p. 402; Rowland & Kjos; Bond (artigo original); Plitt (1976).

## Limitações

- Nenhum resultado é validado em planta; os modelos aparecem como "experimental".
- Uma topologia (moinho de bolas em circuito fechado com ciclones), regime permanente.
- Cinética do moinho de exemplo (origem D): a energia e o P80 dependem dela; a energia do modelo HF não depende do Wi. A faixa de potência da busca é 1,8 a 18 kWh/t vezes a alimentação nova (origem D), sem o Wi; o diagnóstico `power_range` avisa quando ela limita.
- O limite de carga circulante (400 %, origem D) é a restrição ativa no caso sintético.
- O P80 aceito pode estar em qualquer ponto da faixa de tolerância.
- Orçamento da busca fixo pela API (624 avaliações); chamada síncrona, sem cancelamento nem progresso.
- Com o orçamento curto dos testes, o `shgo` não acha projeto confirmável; a energia varia de 9,5 a 11,7 kWh/t entre sementes da evolução diferencial (ver [models/metodos_de_busca.md](models/metodos_de_busca.md)).

## Testes (medidos em 2026-12-15, nesta máquina)

- `uv run pytest -q`: 425 passaram, 3 desmarcados (`slow`), cobertura 95 %, 233 s (após a última onda de correções).
- `uv run pytest -m slow -q --no-cov`: 3 passaram em 213 s (com a máquina carregada; na medição anterior, 38,5 s).
- `ruff check`, `ruff format --check` e `mypy` (estrito) limpos.
- Web: ESLint e Prettier limpos; Vitest 47 passaram; build ok.
- Smoke do executável: a chamada nova a `/api/design/grinding` (direct) foi conferida contra um uvicorn local (200, `ok`, 5,8 s); o executável não foi empacotado localmente.
- Linha de base em c9b92be: pytest 241 passaram; vitest 33 passaram.

## Problemas

- Nenhum em aberto que bloqueie. Pontos menores registrados para depois: o diagnóstico de limite de potência pode aparecer mesmo quando a estimativa de Bond cabe abaixo do limite pedido; o caso de orçamento curto puro com pontos rejeitados é rotulado como especificação inalcançável (sem conselho de repetir a busca).

## Próximas ações

- Abrir o PR da Etapa 1 com o CI verde e pedir a revisão do dono.
- Dono: confirmar o limite padrão de carga circulante de 400 % e decidir se expõe o orçamento da busca na requisição.
- Obter dados de planta de um circuito de moagem para a primeira validação.
- Escrever o spec da Etapa 2.
