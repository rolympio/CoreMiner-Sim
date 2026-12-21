# Síntese de topologias de concentração

Estimativa preliminar de engenharia; não validada com dados de planta.

Este texto explica, em linguagem simples, o que a síntese de topologias (`synthesize_circuit`, CCDS Etapa 2) faz, como avalia cada circuito, o que o ranking quer dizer e onde ele deixa de valer. Todos os parâmetros dos equipamentos são de exemplo (origem D). Voltar para os [modelos](README.md) ou para a [concentração](concentracao.md).

## 1. O que a síntese faz

Você descreve o minério (granulometria e espécies, só Fe e SiO₂), a especificação do produto (Fe mínimo, SiO₂ máximo, P80) e as tecnologias permitidas. O programa:

1. confere se o pedido é fisicamente possível (seção 4);
2. projeta a moagem primária com o projeto inverso da Etapa 1;
3. gera todas as topologias que as regras da gramática permitem (seção 2);
4. ajusta as variáveis de projeto de cada uma com a busca da Etapa 1 e simula (seção 5);
5. confirma cada resultado com uma simulação nova e ordena os que atendem (seção 6).

O resultado traz as alternativas viáveis (cada uma com um `Project` que abre e simula na aba de simulação), as rejeitadas com o motivo, as não dominadas (Pareto), o diagnóstico e os dados que faltam.

## 2. A gramática: blocos, portas e regras

Blocos (papéis) e o equipamento que cada um usa:

| Bloco | Equipamento | Saídas usadas |
|---|---|---|
| deslamagem | ciclone de partição (corte fino) | `underflow` segue; `overflow` (lamas) é rejeito |
| magnético | tambor magnético úmido | `concentrate`; `tailings` |
| espiral | `spiral_3p` | `concentrate`; `tailings`; o `middlings` não tem destino (rejeito) |
| rougher, cleaner, scavenger | flotação reversa | ferro sai em `tails`; quartzo sobe na espuma (`froth`) |
| remoagem | misturador + moinho de bolas HF + ciclone, em circuito fechado | só o `overflow` volta à flotação |
| misturador | `core.mixer` | junta duas correntes |

A alimentação é o overflow do ciclone da moagem primária (Etapa 1). Regras (cada uma é hipótese de engenharia, origem D):

1. **Ordem fixa:** deslamagem, depois pré-concentração, depois flotação. Deslamagem e pré-concentração entram no máximo uma vez e nunca depois da flotação.
2. **Pré-concentração:** nenhuma, tambor magnético ou espiral.
3. **Flotação reversa:** um rougher mais cleaners em série. Padrão: até 2 estágios no total; teto 3.
4. **Scavengers** em série sobre o rejeito do rougher: padrão 1, teto 2.
5. **Remoagem do intermediário:** padrão 1, teto 2. Só existe com flotação e com cleaner ou scavenger. Com uma remoagem, todos os intermediários são juntados; com duas, uma por grupo. A remoagem é um mini circuito fechado: misturador, moinho HF e ciclone.
6. **Reciclos permitidos**, todos para a alimentação do rougher: rejeito do cleaner, concentrado do scavenger e produto da remoagem. Qualquer outro ciclo é erro.
7. **Cada entrada recebe exatamente uma corrente;** correntes são juntadas por misturadores explícitos.
8. **Saída sem destino é rejeito final;** o produto é declarado e não pode ter destino.
9. **Diluição na entrada:** antes de cada circuito um misturador leva a polpa ao % de sólidos alvo da primeira tecnologia: flotação 40 %, espiral 35 %, magnético 30 %, deslamagem 30 % (origem D). A diluição só existe na entrada, não entre estágios.
10. **Tecnologias proibidas** removem toda topologia que as usa; com lista de permitidas, ficam só as que usam apenas essas; lista vazia não gera nada (resultado `infeasible_request`).
11. **Sem espessamento** nesta etapa. O id da topologia é um hash curto da estrutura; a ordem vai do circuito mais simples ao mais complexo.

Quantas topologias: **47** com as regras padrão (2 estágios, 1 scavenger, 1 remoagem) e **131** nos tetos (3, 2, 2). Os limites do pedido (`max_flotation_stages`, `max_scavengers`, `max_regrinds`) ficam entre 0 e o teto. Com `max_flotation_stages=0` ainda sobram circuitos só de deslamagem e pré-concentração, que normalmente são rejeitados pela especificação.

## 3. Variáveis de projeto e faixas (origem D)

Faixas escolhidas em torno da escala dos parâmetros de exemplo; não há dado de planta por trás.

| Bloco | Variável | Faixa | Exemplo |
|---|---|---|---|
| flotação (todos) | tempo de residência | 1 a 10 min | 3 min |
| flotação (todos) | células por banco (inteiro) | 2 a 12 | 6 |
| deslamagem | d50c do ciclone | 5 a 40 µm | |
| magnético | `gv50` | 0,03 a 0,3 | 0,09 |
| magnético | fração de água ao rejeito | 0,5 a 0,95 | 0,784 |
| espiral | unidades em paralelo (inteiro) | 10 a 120 | 40 |
| remoagem | potência do moinho | 50 a 800 kW | 616 kW |
| remoagem | d50c do ciclone | 20 a 80 µm | |

Variáveis inteiras são tratadas como contínuas pela busca e arredondadas antes de simular; o valor reportado é o arredondado.

## 4. Pré-checagem do pedido (linha de mistura)

Antes de simular, o programa confere se o pedido pode existir. Com duas espécies, o teor de qualquer produto é uma mistura: teor(f) = f · (espécie valiosa) + (1 − f) · (ganga), com f entre 0 e 1. A especificação (Fe mínimo e SiO₂ máximo) só é possível se existir um f que satisfaça as duas ao mesmo tempo. Isso pega pedidos contraditórios (por exemplo, um Fe maior que o da espécie valiosa) antes de gastar tempo. É uma condição necessária, não suficiente: passar nela não garante que algum circuito consiga.

Outras recusas imediatas: número de espécies diferente de 2 (limite desta etapa), lista de tecnologias que não gera topologia, P80 alvo abaixo da menor abertura.

## 5. Como um candidato é avaliado

- Para cada topologia, a busca da Etapa 1 (padrão `differential_evolution`) varia as variáveis da seção 3 dentro do orçamento `evaluations_per_candidate`, que é **nominal**: a evolução diferencial avalia no mínimo uma população inicial inteira (max(5, 2n) pontos, n = variáveis do candidato), então o número real de simulações passa do nominal (medido: 23 com orçamento 10 no maior circuito padrão e 34 nos tetos 3/2/2).
- Cada ponto é uma simulação completa do circuito, com a moagem primária já projetada.
- **A penalidade só guia a busca.** Quem decide se o ponto é aceito é `_check_candidate`: simulação convergida, resíduo de massa dentro da tolerância, Fe conservado, especificação atendida.
- **P80 do produto:** aceito até 2 % acima do pedido (folga de 2 %, origem D).
- **Resíduo de massa:** relativo, no máximo max(1e-6 t/h; 1e-8 × sólidos+água da alimentação nova).
- **Reconfirmação:** o melhor ponto é simulado de novo, do zero; só entra no resultado o que essa simulação nova confirma.
- **Reprodutibilidade:** sem corte por tempo (`stopped_by` diferente de `time`), mesma entrada e mesma semente dão resultado idêntico. Com `stopped_by == "time"` isso **não vale**: o conjunto avaliado depende da carga da máquina. Além disso, os circuitos são avaliados dos mais simples aos mais complexos; o corte por tempo (e o por `max_candidates`) deixa de fora justamente limpadoras, scavengers e remoagens e **enviesa o ranking** a favor dos circuitos simples. Resultados cortados por tempo não devem ser comparados entre si.

## 6. Ranking e Pareto

As alternativas viáveis são ordenadas por **recuperação de Fe** (maior primeiro), depois **energia de cominuição** (menor primeiro), depois o id. O Pareto marca as que ninguém supera ao mesmo tempo em recuperação de Fe, teor de Fe e energia.

**O que o ranking significa:** só uma comparação entre circuitos sob os mesmos parâmetros de exemplo. **O que ele não significa:** que o primeiro colocado seja o melhor circuito real, nem que a recuperação ou o teor aparecerão na planta. Os modelos de exemplo são otimistas: o modelo magnético dá cerca de 100 % de recuperação de Fe e a flotação do exemplo é muito seletiva. Recuperações perto de 100 % e SiO₂ de 0,0 % vêm dos parâmetros de exemplo, não de previsão.

## 7. Limites

- Química só de Fe e SiO₂, e exatamente 2 espécies (valiosa = a de maior Fe).
- Recuperação por espécie, não por classe de tamanho.
- Energia só de cominuição (moagem primária + remoagem); flotação, separação magnética e espirais não têm modelo de energia.
- Diluição só na entrada do circuito.
- `magnetic_possible` é fixo em verdadeiro: a gramática sempre permite o tambor magnético úmido como pré-concentração (origem D) e isso não é refinado pelos dados das espécies. Os parâmetros de exemplo dão à espécie de ferro teor magnético 1,0 (otimista), e aplicar tambor úmido à hematita pode não ter sentido industrial: pergunta em aberto para o dono.
- Malha de no máximo 20 aberturas (`SYNTHESIS_MAX_APERTURES`; a Etapa 1 aceita 100): a simulação escala quase linearmente com as peneiras (0,4 s com 8 e 14 s com 100 no maior circuito) e a síntese roda centenas delas. Pedidos acima disso são recusados (HTTP 422, erro no MCP e na CLI), nunca reduzidos.
- A remoagem não baixa o P80 do produto (no exemplo, ficou perto de 102 µm).
- Todos os parâmetros de exemplo são origem D; nenhuma validação com dados de planta.
- Regime permanente.

## 8. Tetos e padrões

| Controle | Padrão do pedido | Teto HTTP | Teto MCP |
|---|---|---|---|
| `max_candidates` | 60 | (do pedido, até 200) | 40 |
| `evaluations_per_candidate` (nominais) | 30 (mín. 10, máx. 2000) | 100 | 100; no modo rápido, 10 |
| aberturas da malha | até 20 (recusa, não reduz) | 20 | 20 |
| `time_budget_s` | 900 (até 3600) | 300 | 120 |

A interface usa 300 s. Os tetos são cortes de engenharia, não física; quando entram em ação aparecem em `experimental`, na busca e na memória de cálculo. No modo rápido do MCP, a moagem da Etapa 1 usa `popsize` 4 e `maxiter` 3.

O relógio do teto de tempo começa **antes** do projeto da moagem primária (1 a 2 min), então a moagem consome o orçamento (a moagem não é interrompida). O teto só é conferido **entre candidatos**: um candidato iniciado termina, e ele tem pelo menos uma população da DE (max(5, 2n) pontos) e, nos tetos HTTP e MCP, no máximo 100 avaliações nominais. A cota real é cerca de max(moagem, teto) mais um candidato. Clientes MCP com timeout de 60 s devem baixar `time_budget_s`. Se o teto de tempo ou de candidatos corta a lista, o resultado diz isso no diagnóstico.

## 9. Como usar

- **Interface:** aba de concentração (`ConcentrationStudio`); "Abrir na simulação" leva o projeto escolhido para a aba de simulação.
- **HTTP:** `POST /api/design/concentration` com `ConcentrationRequest`; devolve o resultado e a memória de cálculo. Pedido inválido: 422. Sem circuito viável: 200 com `status` e `diagnosis`.
- **MCP:** `synthesize_circuit` (pedido; `fast` opcional) e `list_topology_rules` (as regras da seção 2).
- **CLI:** `coreminer synthesize pedido.json [--out saida.json] [--json]` (roda o orçamento inteiro, sem os tetos do HTTP e do MCP).

## 10. Números medidos (caso itabirito → pellet feed)

Sintéticos, de `docs/CCDS_PROGRESS.md` (orçamento reduzido: moagem com `popsize` 4 e `maxiter` 3, 10 avaliações por candidato; 47 topologias): 

- Especificação relaxada (Fe ≥ 55 %, SiO₂ ≤ 8 %, P80 105 µm): 30 das 47 viáveis.
- Fe ≥ 67 %, SiO₂ ≤ 1,5 % com P80 relaxado a 105 µm: 28 das 47 viáveis (19 rejeitadas).
- **Pedido real** (Fe ≥ 67 %, SiO₂ ≤ 1,5 %, P80 45 µm): `no_feasible` pela moagem; o melhor P80 da moagem foi 98,6 µm no teto de 9000 kW (18 kWh/t × 500 t/h).

**O P80 de 45 µm do itabirito real não é atingível com a cinética do moinho de exemplo.** Nada foi afrouxado nesse pedido e nenhum candidato de concentração foi avaliado. Para tratá-lo seriam necessários ensaios de calibração do moinho com o minério real (seletividade e quebra por classe de tamanho) e, depois, dados de planta para validar. O caso de 105 µm serve só como benchmark de teor, não atende o pedido real.
