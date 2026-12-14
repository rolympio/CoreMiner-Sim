# Projeto inverso de moagem (CCDS)

## Potência e geometria do moinho de bolas (`coreminer.design.mill`)

> **Experimental.** Este modelo não foi validado em planta. A equação vem da literatura (origem C), mas o exemplo resolvido da fonte original não foi verificado.

### Equação

Potência líquida de um moinho de bolas com descarga por transbordo (*overflow*):

$$
kW_b = 4{,}879\, D^{0{,}3}\,(3{,}2 - 3J)\,C_s\left(1 - \frac{0{,}1}{2^{\,9 - 10C_s}}\right) + S_s \qquad [\text{kW/t de bolas}]
$$

$$
M_b = 4{,}6 \cdot \frac{\pi}{4} D^2 L J \quad [\text{t}], \qquad P = kW_b \cdot M_b \quad [\text{kW}]
$$

| Símbolo | Significado | Unidade |
|---|---|---|
| D | diâmetro interno aos revestimentos | m |
| L | comprimento interno | m |
| J | fração volumétrica da carga de bolas | – |
| C_s | fração da velocidade crítica | – |
| S_s | fator de tamanho de bola | kW/t |
| 4,6 | densidade aparente da carga de bolas | t/m³ |

### Fontes e qualidade

- **AusIMM**, *Minerals Processing Toolbox*: "Grinding Mill Computer Model – Standard Mill Programmes", MILLCALCv2a, 19/02/2004, pp. 15–16.
  - URL: https://www.ausimm.com/globalassets/insights-and-resources/minerals-processing-toolbox/millcalcv2a.pdf
  - Dá a equação acima, com D interno igual a D do casco menos 0,15 m, densidade 4,6 da carga de bolas e acréscimo de 16 % para descarga por grade.
  - Atribui a equação à p. 402 de *Design and Installation of Comminution Circuits* (Mular & Jergensen, eds., SME) e cita o capítulo de C. A. Rowland, "Selection of Rod Mills, Ball Mills, Pebble Mills and Regrind Mills".
- **Soares, A.; Almeida, J.** (Metso, Brasil), "Multi-Compartment Rod/Ball Mill Evaluation on Bauxite Operation", eq. 4.
  - URL: https://www.metso.com/globalassets/orphaned/multi-compartment-rodball-mill-evaluation-on-bauxite-operation.pdf
  - Usa a mesma forma, com D em metros e um fator de 1,16.
  - Informa 753 kW calculados para o compartimento de bolas de uma planta, mas não informa diâmetro nem comprimento. Esse valor serve apenas como ordem de grandeza e não entra em teste.
- **O que não foi verificado:**
  - a página 402 de Mular & Jergensen, o capítulo de Rowland e qualquer exemplo resolvido da fonte primária;
  - um livro-texto acessível com a equação e exemplo (Wills & Finch, 8ª ed., cap. 7, ou a eq. 7.63 citada pelo ScienceDirect).
- **Livro consultado sem a equação:** Sbárbaro, D.; del Villar, R. (eds.), *Advanced Control and Supervision of Mineral Processing Plants*, série Advances in Industrial Control, Springer, Londres, 2010 (ISBN 978-1-84996-105-9; e-ISBN 978-1-84996-106-6).
  - O livro não traz a equação de Bond/Rowland para moinho de bolas nem um exemplo resolvido de potência.
  - O cap. 5 (D. Sbárbaro), eq. 5.22, p. 223, cita apenas o modelo empírico de Austin para moinho SAG, Mp = k·D^2,5·L·(1 − A·J)·f(φ)·(…). Os parâmetros k e A são experimentais e não têm valor no texto, por isso o modelo não serve aqui.
- Em lugar do exemplo da fonte, o teste usa o cálculo manual independente abaixo. O dono do projeto pode fornecer depois a página do livro-texto para que esse teste passe a usar o exemplo da fonte.

### Simplificações e hipóteses

| Item | Valor | Origem |
|---|---|---|
| Fator de tamanho de bola S_s | 0. Rowland o aplica só com D > 3,3 m, e a interface não recebe o tamanho de bola. Para moinhos grandes, a potência fica levemente subestimada. | D |
| Tipo de descarga | transbordo (sem o fator 1,16 de grade) | C |
| Densidade da carga de bolas | 4,6 t/m³ | C (AusIMM) |
| L/D padrão de `size_mill` | 1,5 | D |
| Enchimento padrão J | 0,35 | D |
| Fração da velocidade crítica padrão | 0,75 | D |
| Diâmetro interno máximo de um moinho (`SINGLE_MILL_MAX_DIAMETER_M`) | 6,0 m. É uma escolha conservadora do plano, não um dado de catálogo. Acima dele, a potência se divide igualmente entre n moinhos iguais. | D |

### Cálculo manual de verificação

Entradas: D = 4,0 m, L = 6,0 m, J = 0,35 e C_s = 0,75 (S_s = 0).

| Passo | Expressão | Valor |
|---|---|---|
| 1 | D^0,3 = exp(0,3 · ln 4) | 1,515717 |
| 2 | 3,2 − 3 · 0,35 | 2,15 |
| 3 | 2^(9 − 7,5) = 2^1,5 | 2,828427 |
| 4 | 1 − 0,1 / 2,828427 | 0,964645 |
| 5 | kW_b = 4,879 · 1,515717 · 2,15 · 0,75 · 0,964645 | 11,5031 kW/t |
| 6 | volume de bolas = π/4 · 4² · 6 · 0,35 | 26,3894 m³ |
| 7 | M_b = 4,6 · 26,3894 | 121,391 t |
| 8 | P = 11,5031 · 121,391 | **1396,4 kW** |

`tests/test_design_mill.py::test_power_matches_source_worked_example` exige esse valor com tolerância relativa de 0,1 %. O código devolve 1396,378 kW.

### Dimensionamento (`size_mill`)

1. Dada a potência requerida P, busca-se D por `scipy.optimize.brentq` em P(D, L = (L/D) · D) = P/n. A potência cresce com D^3,3, então a raiz é única.
2. O número de moinhos é n = ⌈P / P(D_máx)⌉, com D_máx = 6,0 m (hipótese D).
3. `diameter_m` e `length_m` são de cada moinho. `absorbed_power_kw` é a potência total dos n moinhos.
4. O resultado é **experimental**. A constante `coreminer.design.mill.EXPERIMENTAL` traz o texto que as etapas seguintes acrescentam a `DesignResult.experimental`.
