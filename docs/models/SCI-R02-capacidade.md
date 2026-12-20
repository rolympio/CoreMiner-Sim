# SCI-R02 | Carga por equipamento e resposta dos modelos v1

**Conclusão.** Em 54 cenários sintéticos, três campos de dimensionamento não alteraram as correntes nem os indicadores. Para as duas associações em paralelo, a invariância é consistente com unidades idênticas alimentadas igualmente, sem limite de capacidade. Na desaguadora, a largura não entra na expressão de umidade. Isso delimita o modelo atual. Não demonstra que a largura seja irrelevante na planta.

Base examinada em 20/12/2026: CoreMiner-Sim `2b7c2575d613857af16ada7aef50cadbdfc133ed`. A investigação não modifica as equações e não diz respeito à geometria do SagMill.

## Experimento reproduzível

Execute `uv run pytest -q --no-cov tests/test_capacity_sensitivity.py`. O teste chama os métodos oficiais calculate e indicators. O caso sintético de referência é FEED7 de tests/test_ch10_benchmarks.py, com hematita e quartzo, sete classes e 160 t/h de sólidos. A água de referência é 240 t/h. O segundo regime usa 80 t/h de água. Ambos são multiplicados, junto com os sólidos, por 0,25, 1 ou 4. As hipóteses de divisão uniforme e os fatores de escala são escolhas de ensaio, sem calibração industrial.

Em cada combinação de três modelos, dois regimes, três escalas e três fatores (2, 3, 5), foram feitas quatro avaliações, totalizando 216 execuções. Em cada uma, verificou-se a conservação de água e dos sólidos por classe e espécie com tolerância absoluta de 10⁻¹⁰ t/h.

1. Referência com parâmetros de exemplo.
2. Mudança isolada de quantidade ou largura, exigindo igualdade exata das saídas e indicadores com a referência.
3. Alimentação dividida pelo fator e saídas somadas para unidades idênticas, com tolerância absoluta de 10⁻¹⁰ t/h. Para a desaguadora, isso compara uma tela larga com faixas paralelas ideais. O ensaio verifica proporcionalidade, sem representar redistribuição lateral ou canais preferenciais.
4. Controle positivo com um campo ativo, exigindo diferença superior a 10⁻⁸ t/h em pelo menos um componente de saída.

| Modelo | Campo sem efeito observado | Controle positivo com FEED7 | Resultado antes → depois |
|---|---|---|---|
| IdealScreen | units_in_parallel | Eficiência de 0,90 para 0,65 | Sólidos no passante de 64,8 para 46,8 t/h |
| KnelsonConcentrator | units_in_parallel | Recuperação máxima de 85% para 55% | Sólidos no concentrado de 39,628968 para 18,628968 t/h |
| DewateringScreen | screen_width_m | Comprimento de 3,658 para 1,829 m | Umidade prevista de 18,364677% para 21,028538% |

## Interpretação e recomendações

**Peneira ideal.** Em classification.py a partição depende da malha, da distribuição e da eficiência prescrita. A água retida depende dos sólidos retidos e da umidade especificada. Dividir igualmente a alimentação e recombinar os produtos preserva esses resultados. A [síntese de Wills sobre eficiência de peneiramento](https://www.sciencedirect.com/topics/engineering/screening-efficiency) distingue capacidade por área e eficiência. Com duas unidades iguais, a carga de referência cai para 80 t/h de sólidos por unidade. Não há área ou curva de capacidade suficientes para inferir uma nova eficiência.

**Knelson.** Em gravity_models.py, recuperação por tamanho e ordem de densidade são aplicadas à matriz da alimentação. A água no concentrado é limitada pela disponibilidade. A [ficha FLS do KC-CD12](https://www.flsmidth.com/-/media/brochures/brochures-products/precious-metals-recovery/knelson-concentrator-cd12-spec-sheet.pdf#page=1) especifica limites separados para sólidos e vazão volumétrica. O exemplo do simulador não identifica esse modelo comercial. Não transferir seus limites nem inferir recuperação só pelo número de unidades. Solicitar modelo, vazões por unidade, água de fluidização, ciclo e recuperação medida por faixa granulométrica.

**Peneira desaguadora.** Em dewatering.py, tempo de residência é comprimento dividido pela velocidade de transporte. A largura não participa. O [resumo de Ng (1990)](https://journals.sagepub.com/doi/10.1243/PIME_PROC_1990_204_169_02) descreve ensaios com carvão úmido e excitação vibratória. O resumo não fundamenta uma correção universal por largura. Com 160 t/h, aumentar a largura de 0,914 para 1,828 m reduz a carga linear de 175,05 para 87,53 t/h por metro. Para identificar efeito físico, medir espessura do leito, água drenada, umidade e velocidade, variando largura a vazão fixa e repetindo a carga linear fixa.

**Decisão proposta para revisão.** Preservar a partição v1. Identificar os três campos como dados de dimensionamento na interface e avaliar indicadores separados de carga por unidade e por largura. Não usar esses campos como variáveis de otimização da recuperação sem dados. Se novos indicadores forem aprovados, atualizar o teste de caracterização para separar medidas de carga e resultados de separação. Validação industrial pendente.
