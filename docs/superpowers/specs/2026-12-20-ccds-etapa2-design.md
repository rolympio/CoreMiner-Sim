# CCDS Etapa 2: síntese de topologias e concentração (itabirito → pellet feed)

Data: 2026-12-20. Origem: Prompt Master do dono (seções 10, 14, 16, 20 a 22, 26 fases 3 e 4, 31 a 33). Continua o [spec da Etapa 1](2026-12-14-ccds-design.md), já na `main`. Este documento cobre só a **Etapa 2**.

## Intenção

Dado um minério de ferro (itabirito) e a especificação de um concentrado para pellet feed, o sistema gera circuitos candidatos de moagem e concentração, simula cada um no solver oficial, otimiza as variáveis contínuas de cada um, e devolve as alternativas ordenadas, com o motivo de cada recusa. Tudo isso fica acessível também às funções de IA (MCP, skills, CLI, API pública), como a Etapa 1 já ficou.

Caso de partida (o do Prompt Master, seção 19): 500 t/h de itabirito com 42% de Fe; concentrado com **Fe ≥ 67%**, **SiO₂ ≤ 1,5%** e **P80 = 45 µm**; prioridade a baixo consumo de energia e alta recuperação.

## Estado de partida (verificado em 2026-12-20)

- `main` em 2b7c257, CI verde. Etapa 1 (`src/coreminer/design/`): moagem fechada com ciclones, 5 métodos de busca, endpoint `POST /api/design/grinding`, aba de projeto na interface, memória de cálculo.
- Camada de IA (PR #53, na `main`): API pública `import coreminer`, CLI (`coreminer optimize`, `simulate`...), servidor MCP com 13 ferramentas (`run_optimization` chama `design_grinding`), 16 skills (`coreminer-circuit-design`), pacotes de integração, endurecimento de segurança (modo seguro, sem `file_path` via HTTP, modelos do usuário desligáveis).
- Equipamentos de concentração já nativos: `concentration.flotation`, `flotation_klimpel`, `flotation_king` (saídas `froth`/`tails`; na flotação **reversa** o ferro sai em `tails`), `wet_drum_magnetic`, `gravity`, `spiral_3p`, `jones_whims`, `reichert_cone`, `baum_jig`, `shaking_table`, peneiras, `dewatering.thickener`, `kynch_thickener`. O exemplo `iron_ore_project` usa hematita (5,26 t/m³, 69,9% de Fe) e quartzo (2,65 t/m³, 100% de SiO₂), 60% de hematita na alimentação, o que dá ~42% de Fe.
- Limites do que existe: as espécies só têm teor de **Fe e SiO₂** (sem Al₂O₃, P, Mn, PPC); flotação e separação magnética trabalham **por espécie, não por classe de tamanho**; só o moinho tem modelo de energia; os parâmetros de exemplo são hipóteses (origem D).

## Metas

1. **Gramática de processos** (dados + regras), que gera de forma determinística uma lista finita de topologias válidas, sem duplicatas.
2. **Avaliação por candidato:** monta o `Project`, define as variáveis de projeto contínuas (volume de célula e tempo de residência da flotação, número de espirais, intensidade da separação magnética, potência e corte da moagem e da remoagem), otimiza com os métodos de busca da Etapa 1 e confere a especificação com restrições duras (Fe, SiO₂, P80).
3. **Ranking e conjunto não dominado** por recuperação de Fe, teor e energia, com o motivo de cada candidato recusado.
4. **Diagnóstico de inviabilidade** para o pedido inteiro (por exemplo, teor de Fe acima do teto físico dado pela espécie mais rica), sem nunca alterar a especificação por conta própria.
5. **Exportação:** cada alternativa é um `Project` que abre e simula igual na aba de simulação.
6. **Integração com a IA, parte do escopo:** ferramenta MCP, skill atualizada, subcomando da CLI, símbolos da API pública, endpoint HTTP e entrada na aba de projeto da interface (detalhes abaixo).
7. Memória de cálculo reproduzível (versão da gramática, hashes das topologias, sementes, tolerâncias, origem dos dados).

## Não metas

CAPEX, OPEX e catálogo comercial (Etapa 3); NSGA-II e otimização multiobjetivo com fronteira de Pareto completa (Etapa 3 em diante: aqui só o filtro de não dominados); britagem e HPGR na síntese; cobre sulfetado e outros minérios; recuperação por classe de tamanho e liberação mineral; incerteza e robustez; RAG, modelos substitutos, GNN, aprendizado por reforço; vídeos e livro.

## Antimetas

- Apresentar o circuito vencedor como validado em planta. O ranking é **comparativo, sob parâmetros de exemplo de origem D**.
- Segundo motor de cálculo ou segundo solver: a síntese só monta grafos e chama `simulate`.
- Aceitar candidato não convergido, com balanço fora da tolerância ou que viole a especificação obrigatória.
- Combinações sem sentido industrial entrarem na lista (a gramática existe para impedir isso).
- Inventar parâmetros, referências ou catálogos; atribuir energia a equipamentos que não têm modelo de energia (a energia reportada é só a de cominuição, e isso é dito no resultado).
- A camada de IA contornar as validações do núcleo ou os controles de segurança da #53.

## Restrições

- Nenhuma dependência nova (SciPy, NumPy e Pydantic já bastam). Funciona offline.
- Núcleo sem FastAPI; `api.py` só traduz HTTP; interface não calcula.
- Cada hipótese nova é rotulada origem D no código, nos resultados e na documentação; o aviso "Estimativa preliminar de engenharia; não validada com dados de planta" permanece.
- A camada de IA segue o endurecimento da #53: validação estrita de entradas, nada de `file_path` por HTTP, ferramentas com limites de tempo e de candidatos.
- Os testes existentes e o CI (core, web, windows-package, inventory) continuam verdes; o teste de fumaça do executável passa a chamar também o novo endpoint com um pedido barato.

## Abordagens consideradas

- **A (escolhida): gramática com superestrutura + otimização contínua por candidato.** Reaproveita simulador, métodos de busca e memória de cálculo; resultado explicável e reproduzível. Limite: só encontra topologias que a gramática prevê.
- B: busca evolutiva sobre grafos livres. Mais flexível, mas a maioria dos grafos é inválida e cada avaliação leva segundos; descartada.
- C: MINLP. Exige equações analíticas; os modelos são caixas-pretas de simulação; descartada.

## Projeto

### 1. Gramática (`src/coreminer/design/topology/`)

Papéis de bloco (cada um mapeia para um tipo de equipamento existente e para as portas dele): moagem primária fechada (bloco da Etapa 1), deslamagem (ciclone em corte fino), pré-concentração (tambor magnético úmido ou espiral), flotação reversa rougher, scavenger e cleaner, remoagem do intermediário (moinho + ciclone), desaguamento final.

Regras (dados, não código espalhado): cada porta de saída tem destino (outro bloco ou produto); cada entrada recebe exatamente uma corrente (misturadores explícitos para juntar); reciclos só os declarados (rejeito do cleaner para o rougher, concentrado do scavenger para o rougher, remoagem); no máximo 2 estágios de flotação em série mais 1 scavenger e 1 remoagem por padrão (configurável, com teto); deslamagem e pré-concentração no máximo uma vez, antes da flotação; separação magnética só entra se a espécie tiver teor magnético diferente (`magnetic_grade_by_species`); tecnologias proibidas ou exigidas pelo usuário filtram a lista; ordem canônica e hash estrutural para eliminar duplicatas.

Poda **antes** de simular: grafo inválido, produto sem origem e teto físico de teor (o Fe do concentrado não passa do Fe da espécie mais rica, 69,9% no exemplo).

### 2. Pedido e resultado

`ConcentrationRequest` (Pydantic, limites de tamanho desde o início): malha, espécies com `fe_percent` e `sio2_percent`, alimentação por classe e espécie, % de sólidos, especificações obrigatórias (Fe mínimo, SiO₂ máximo, P80, recuperação mínima opcional) separadas das metas desejáveis, tecnologias permitidas/proibidas, limite de estágios, método de busca, semente, orçamento por candidato e `max_candidates`, mais os campos de moagem já existentes da Etapa 1 (Wi com origem A–E etc.).

`ConcentrationResult`: `alternatives` (cada uma com `project`, `topology_id`, teor de Fe e SiO₂, recuperação de Fe e mássica, P80, energia de cominuição, carga circulante, restrições ativas, `experimental`, `missing_data`), `rejected` (topologia e motivo), `pareto_ids`, `status` (`ok`, `no_feasible`, `infeasible_request`), `diagnosis` e `memory`.

### 3. Avaliação

Para cada topologia sobrevivente: valores iniciais (origem D) para os parâmetros de cada equipamento, variáveis de projeto com limites documentados, objetivo = maximizar recuperação de Fe sujeita às restrições duras, desempate por energia; o simulador oficial confirma o resultado final (mesmo princípio da Etapa 1). Orçamento por candidato e tempo total limitados e informados; candidatos avaliados em ordem estável.

### 4. Integração com a IA (obrigatória)

- **MCP:** nova ferramenta `synthesize_circuit` (entrada `ConcentrationRequest`, limites de tempo e de candidatos aplicados no servidor), e `list_topology_rules` (somente leitura). Registradas no mesmo registro de ferramentas do `mcp_server.py`, com validação estrita e o mesmo `validation_notice`.
- **Correção da Etapa 1 na camada de IA:** `run_optimization` hoje usa por padrão o orçamento curto (5 e 8), que as revisões acharam frágil; passa a usar o orçamento padrão do núcleo, com o modo rápido só quando pedido.
- **Skills:** `coreminer-circuit-design` e `coreminer-equipment-sizing` atualizadas (procedimento, limites, o que dizer ao usuário sobre hipóteses de origem D); nova skill só se a revisão achar que o procedimento não cabe nas existentes.
- **CLI:** subcomando `coreminer synthesize`; **API pública:** exportar `ConcentrationRequest`, `ConcentrationResult` e a função de síntese.
- **HTTP:** `POST /api/design/concentration` (`operation_id` `designConcentration`), com o `ai-plugin.json`/OpenAPI dos pacotes atualizados.
- **Interface:** seção de concentração dentro da aba "Circuit Design & Optimization", tabela de alternativas, "Abrir na simulação" por alternativa.
- **Evidências:** o demo e as evidências do MCP ganham um caso da síntese.

### 5. Documentação

`docs/models/sintese_de_topologias.md` (gramática, regras, variáveis, hipóteses origem D, limites), atualização de `docs/CCDS_*.md`, da skill e do guia de integrações.

## Critérios de aceitação

1. O pedido de itabirito (acima) devolve a lista de candidatos enumerados (pelo menos 8 topologias distintas e válidas), cada um simulado no solver, com veredito e motivo; se nenhum atende à especificação, devolve diagnóstico (nunca inventa resultado). Um pedido relaxado, que o modelo de exemplo consegue atender, devolve pelo menos um candidato viável: serve de teste de regressão.
2. Todo `project` devolvido converge, fecha o balanço de massa e de água dentro da tolerância relativa e conserva o ferro (Fe da alimentação = Fe dos produtos).
3. Propriedades da gramática testadas: todo grafo gerado é válido (sem porta solta, sem ciclo não declarado), a enumeração é determinística e sem duplicatas, e regras de usuário (proibir/exigir tecnologia) filtram corretamente.
4. Reprodutibilidade: mesmo pedido e mesma semente dão o mesmo ranking.
5. Especificação fisicamente impossível (por exemplo, Fe ≥ 70% com hematita de 69,9%) é rejeitada cedo, antes de simular, com diagnóstico claro.
6. Uma alternativa exportada abre e simula na aba de simulação com o mesmo resultado, direto no núcleo e pelos dois endpoints HTTP.
7. Camada de IA: ferramenta MCP, subcomando da CLI, símbolos da API pública, skill atualizada e endpoint existem e são testados (inclusive pelo `handle_jsonrpc_message`); os limites de tempo e de candidatos valem; os testes de segurança da #53 continuam verdes; nenhuma dependência nova.
8. Testes antigos e CI verdes, incluindo o teste de fumaça do executável chamando o novo endpoint.

## Decisões minhas (para você conferir)

- Limites padrão da gramática: no máximo 2 estágios de flotação em série, 1 scavenger, 1 remoagem, 1 deslamagem, 1 pré-concentração (origem D, configuráveis até um teto).
- Ranking: recuperação de Fe primeiro (com a especificação como restrição dura), energia de cominuição como desempate; filtro de não dominados em recuperação, teor e energia. O Pareto completo e o NSGA-II ficam para depois.
- Química restrita a Fe e SiO₂ porque é o que as espécies carregam; Al₂O₃, P, Mn e PPC dependem de ampliar o modelo de espécies (fora desta etapa, registrado como limite).
- Orçamento padrão por candidato menor que o da moagem isolada, para a lista inteira caber em minutos; a camada de IA aplica tetos de tempo e de candidatos.

## Deixado para quem for construir

Formato exato dos identificadores de topologia, limites numéricos das variáveis de projeto por equipamento, valores iniciais dos parâmetros de exemplo, layout da seção na interface, e a ordem exata de enumeração.
