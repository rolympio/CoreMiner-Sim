# CCDS: requisitos científicos da Etapa 1

Este documento diz quais modelos o projeto inverso de moagem usa, de onde vêm as equações, onde valem, o que é hipótese e o que faltaria para validá-los. Só cita fontes que foram lidas; o que não foi lido está dito como tal. Detalhes e tabelas de verificação em [models/projeto_inverso.md](models/projeto_inverso.md).

**Nenhum resultado do CCDS é validado em planta.** Os modelos aparecem como "experimental" no resultado e na memória de cálculo.

## Classes de origem dos dados

A medido, B comparável, C literatura, D hipótese, E desconhecido. O Wi de Bond é informado com a origem; O Wi só entra na verificação de Bond (ordem de grandeza); a potência do moinho vem da cinética, que é dado "indispensável" para um projeto real. Wi de origem D ou E marca o resultado como preliminar e aparece como dado "indispensável" em `missing_data` (B e C: "desejável"; A: não listado).

## Modelos e equações

| Grandeza | Modelo | Fonte e estado da verificação |
|---|---|---|
| Potência do moinho de bolas | Bond na forma de Austin (1990), Eq. (6): P = 7,33·J·(1 − 0,937·J)·φc·(1 − 0,1/2^(9 − 10·φc))·ρb·L·D^2,3 [kW] | Lida no PDF (Austin, *Minerals & Metallurgical Processing*, fev. 1990, p. 58). Conferida contra três moinhos publicados (Rogers, Austin & Brame 1986; Arbiter & Harris 1984, lidos no PDF): desvios de −0,9 %, −3,9 % e −9,3 %. Cálculo manual independente no teste (1415,75 kW para D 4 m, L 6 m). Origem C. |
| Verificação cruzada da potência | Forma por tonelada de bolas (Bond/Rowland) | Fontes secundárias (AusIMM MILLCALCv2a; Soares & Almeida, Metso). Concordância de 0,4 % nas constantes. A fonte primária (Mular & Jergensen, p. 402) não foi lida. |
| Energia específica de Bond (só verificação) | W = 10·Wi·(1/√P80 − 1/√F80) [kWh/t] | Lei de Bond na forma de uso corrente; o artigo original de Bond não foi lido. Teste com o caso manual Wi 12, F80 10000 µm, P80 100 µm → 10,8 kWh/t. |
| Granulometria do produto do moinho | Moinho Herbst-Fuerstenau (`grinding.ball_mill_hf`) do simulador | Modelo da biblioteca R. P. King (2001) do simulador (`docs/models/biblioteca_king.md` registra a conferência da biblioteca; esta etapa não a refez). A **cinética usada no projeto é a de exemplo (origem D)**, não calibrada para nenhum minério. |
| Classificação na busca | Ciclone de partição (`grinding.partition_cyclone`), nitidez 2 e 20 % da água ao underflow | Origem D; só guia a busca, não entra no resultado final. |
| Classificação no resultado | Correlações de Plitt (bateria `classification.cyclone_battery`) | Equações conferidas no SysCAD (`docs/models/classificacao.md`); o artigo de Plitt (1976) não foi consultado. Calibração padrão F1 a F4. Proporções geométricas Di/Dc, Do/Dc, Du/Dc, h/Dc de origem D. |
| Balanço do circuito | `coreminer.project.simulate`, reciclo por ponto fixo de Wegstein | Solver existente; resíduo global de massa exigido ≤ max(1e-6 t/h; 1e-8 × (sólidos + água) da alimentação nova), constante do programa (hipótese, origem D; o solver usa 1e-9 da alimentação no próprio teste de fechamento). A 100 t/h a 70 % de sólidos dá 1,43e-6 t/h; a 10000 t/h, 1,43e-4 t/h. |

## Domínios de validade

- Moinho: os três moinhos de comparação têm de 3,35 a 5,5 m de diâmetro e J de 0,335 a 0,40. O dimensionamento limita cada moinho a 6,0 m (hipótese D) e divide a potência entre moinhos iguais acima disso. A Eq. (6) não tem termo para a polpa nem para o tipo de descarga.
- Bond: só para F80 > P80. A verificação compara ordem de grandeza: no benchmark sintético, a energia do projeto ficou 1,76 vezes a de Bond (faixa de sanidade 0,5 a 2,0, hipótese D). A energia do modelo HF não depende do Wi; a razão é propriedade deste caso sintético, não validação.
- Plitt: pressão de projeto entre 50 e 150 kPa (hipótese D, dentro da faixa de 30 a 250 kPa em que o modelo do simulador não emite aviso). Sólidos na alimentação do ciclone entre 30 % e 60 % em massa (hipótese D).
- Malha: o P80 alvo deve estar acima da menor abertura; com menos de 8 classes o F80 é interpolado e o resultado avisa.

## O que é experimental

- A potência do moinho (equação de literatura sem validação nesta aplicação).
- A cinética do moinho (exemplo, origem D) e, portanto, a energia específica e o P80.
- A calibração e a geometria do ciclone.
- O limite de carga circulante padrão de 400 % (origem D).
- A busca `bayesian` (implementação própria sem biblioteca de referência).

## O que seria preciso para validar

- Dados de planta de pelo menos um circuito fechado de moagem: granulometria completa da alimentação nova, do produto do moinho, do overflow e do underflow; vazões de sólidos e água; potência do moinho medida; geometria e pressão dos ciclones.
- Wi de Bond medido em laboratório para o mesmo minério.
- Calibração da cinética do moinho (S e B por classe) e dos fatores F1 a F4 de Plitt com esses dados.
- Comparação do projeto inverso com o circuito real: dado o P80 medido como alvo, a potência e a bateria propostas deveriam ficar perto das instaladas.

## Decisões em aberto

- **Limite de carga circulante padrão de 400 %.** Hipótese de projeto (origem D), sem fonte. É a restrição ativa no caso sintético e a energia depende dela. O usuário pode trocá-lo (`max_circulating_load_percent`); o padrão precisa de confirmação do dono.
- **Orçamento da busca não exposto.** Pela API ele é sempre de 624 avaliações; expô-lo na requisição fica para decisão posterior.
- **Tolerância do P80.** Padrão de ±2 % (decisão do plano, ajustável na requisição). O projeto aceita qualquer P80 dentro da faixa; não o centra no alvo.

## Etapa 2: síntese de topologias de concentração

Estimativa preliminar de engenharia; não validada com dados de planta. Detalhes em [models/sintese_de_topologias.md](models/sintese_de_topologias.md).

- **Equações novas:** nenhuma de literatura. A síntese usa os modelos de exemplo do simulador (flotação, tambor magnético, espiral, moinho HF, ciclone de partição), todos com parâmetros de origem D. Nenhuma fonte nova foi citada ou lida.
- **Linha de mistura (pré-checagem):** com 2 espécies, teor(f) = f · valiosa + (1 − f) · ganga, f em [0, 1]; a especificação só é possível se algum f atende Fe e SiO₂. É condição necessária, não suficiente (origem D).
- **Hipóteses novas, origem D:** gramática e tetos de estágios, scavengers e remoagens; faixas das variáveis de cada bloco; diluição de entrada de 40/35/30/30 % de sólidos (flotação/espiral/magnético/deslamagem); misto da espiral e lamas como rejeito; folga de 2 % no P80 do produto; resíduo de massa relativo, max(1e-6 t/h; 1e-8 × (sólidos + água)); `magnetic_possible` fixo em verdadeiro.
- **Experimental:** recuperações e teores. O modelo magnético dá cerca de 100 % de recuperação de Fe e a flotação do exemplo é muito seletiva; o ranking só compara circuitos sob os mesmos parâmetros de exemplo.
- **Limites:** 2 espécies, só Fe e SiO₂; recuperação por espécie e não por classe; energia só de cominuição; diluição só na entrada; a remoagem não baixa o P80 do produto.
- **O P80 de 45 µm do itabirito real não é atingível** com a cinética de moinho de exemplo (melhor P80 98,6 µm no teto de 9000 kW).
- **Para validar:** calibração do moinho (S e B por classe) com o minério real; dados de planta de flotação, separação magnética e espirais (recuperação por espécie e por classe, energia, teores); comparação do circuito sugerido com o instalado.
- **Decisões em aberto:** padrões `max_candidates` 60, `evaluations_per_candidate` 30 e `time_budget_s` 900 (a interface usa 300) e os tetos de HTTP e MCP são controles de engenharia, a confirmar com o dono.
