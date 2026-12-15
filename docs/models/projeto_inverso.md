# Projeto inverso de moagem (CCDS)

## Potência e geometria do moinho de bolas (`coreminer.design.mill`)

> **Experimental.** É uma estimativa de projeto, sem validação em planta. A equação é de literatura (origem C). Frente a três moinhos publicados, a previsão fica entre −1 % e −9 % da potência impressa.

### Equação principal: Bond na forma de Austin (1990), Eq. (6)

$$
m_p = 7{,}33\,J\,(1 - 0{,}937\,J)\,\phi_c\left(1 - \frac{0{,}1}{2^{\,9 - 10\phi_c}}\right)\rho_b\,L\,D^{2{,}3} \qquad [\text{kW}]
$$

| Símbolo | Significado | Unidade |
|---|---|---|
| D | diâmetro interno aos revestimentos | m |
| L | comprimento interno | m |
| J | fração de enchimento por bolas (porosidade do leito 0,4) | – |
| φ_c | fração da velocidade crítica | – |
| ρ_b | densidade verdadeira das bolas | t/m³ |

**Fonte primária (lida no PDF):** Austin, L. G., "A mill power equation for SAG mills", *Minerals & Metallurgical Processing*, fevereiro de 1990, p. 58, Eq. (6).
- Austin apresenta a Eq. (6) como a equação de potência de moinho de bolas de Bond, para comparar com o seu modelo. A mesma página define ρ_b como a densidade verdadeira das bolas em t/m³, com D e L em metros.
- A equação não tem termo para a polpa nem para o tipo de descarga.
- O volume da revista e o DOI não estão impressos nas páginas lidas, por isso não são citados aqui.

### Verificação cruzada: forma de Bond/Rowland por tonelada de bolas (fontes secundárias)

$$
kW_b = 4{,}879\, D^{0{,}3}\,(3{,}2 - 3J)\,\phi_c\left(1 - \frac{0{,}1}{2^{\,9 - 10\phi_c}}\right) + S_s \quad [\text{kW/t de bolas}], \qquad P = kW_b \cdot M_b
$$

- **AusIMM**, *Minerals Processing Toolbox*: "Grinding Mill Computer Model – Standard Mill Programmes", MILLCALCv2a, 19/02/2004, pp. 15–16.
  - URL: https://www.ausimm.com/globalassets/insights-and-resources/minerals-processing-toolbox/millcalcv2a.pdf
  - Atribui a fórmula à p. 402 de *Design and Installation of Comminution Circuits* (Mular & Jergensen) e usa uma carga de bolas de 4,6 t/m³ aparente.
- **Soares, A.; Almeida, J.** (Metso, Brasil), "Multi-Compartment Rod/Ball Mill Evaluation on Bauxite Operation", eq. 4.
  - URL: https://www.metso.com/globalassets/orphaned/multi-compartment-rodball-mill-evaluation-on-bauxite-operation.pdf
  - Usa a mesma forma, com D em metros.
- **Equivalência com a Eq. (6).** Com a massa de bolas M_b = 0,6·ρ_b·(π/4)·D²·L·J (porosidade 0,4 de Austin), a Eq. (6) vale 15,55·(1 − 0,937J)·φ_c·(…)·D^0,3 kW/t. A forma acima vale 4,879·3,2 = 15,61 vezes (1 − 0,9375J). As constantes concordam dentro de 0,4 %, e um teste verifica isso (`test_power_agrees_with_bond_rowland_per_ton_form`).

### Dados publicados usados como teste (lidos nos PDFs)

| Moinho | D × L (m) | J | φ_c | Potência impressa | Eq. (6) | Desvio | Tolerância do teste |
|---|---|---|---|---|---|---|---|
| Rogers, Austin & Brame (1986), Tabela 1, p. 241, descarga por grade | 3,35 × 7,9 | 0,35 | 0,70 | 1180 kW (motor, "uncorrected") | 1169,5 kW | −0,9 % | ±5 % |
| Idem, descarga por transbordo | 5,0 × 11,1 | 0,335 | 0,73 | 4350 kW (motor, "uncorrected") | 4181,5 kW | −3,9 % | ±5 % |
| Arbiter & Harris (1984), Tabela 6, p. 9 | 5,5 × 5,5 | 0,4 | 13 rpm ÷ (42,3/√5,5) = 0,721 | 3060 kW (elétrica) | 2776,8 kW | −9,3 % | ±10 % |

Referências completas:
- Rogers, R. S. C.; Austin, L. G.; Brame, K. A., "Mill sizing for phosphate grinding in mills of 0.2 to 5 meters in diameter", *Minerals and Metallurgical Processing*, novembro de 1986.
- Arbiter, N.; Harris, C. C., "Scale-Up Problems With Large Ball Mills", *Minerals and Metallurgical Processing*, maio de 1984.

Por que essas tolerâncias:
- A Eq. (6) dá potência líquida, e os valores publicados são de motor (Rogers) ou elétricos (Arbiter & Harris). A previsão deve, portanto, ficar abaixo deles, e o teste também verifica isso.
- No caso de Arbiter & Harris, os 3060 kW não são medição. A nota da tabela diz que vêm de figuras práticas de potência por tonelada da literatura. Por isso a tolerância é de 10 %, declarada aqui, e não um afrouxamento silencioso.
- Para φ_c usei 42,3/√D (rpm) como velocidade crítica, a expressão da AusIMM.
- As evidências não são independentes entre si: dois dos três moinhos (Rogers, Austin & Brame, 1986) vêm do mesmo grupo de autores da Eq. (6) (Austin é coautor). O único caso de outro grupo, Arbiter & Harris, é o de maior desvio (−9,3 %) e passa com folga pequena na tolerância de 10 %. A ρ_b de 7,8 t/m³ foi conferida contra os 4,7 t/m³ aparentes da mesma Tabela 1 de Rogers, o que torna essa conferência parcialmente circular.

### O que não foi verificado

- A constante 4,879 e o termo S_s não aparecem impressos em nenhum dos PDFs da Springer lidos. Na forma por tonelada eles vêm só da AusIMM e da Metso. S_s = 0 continua sendo hipótese (origem D).
- Não foram lidos: a p. 402 de Mular & Jergensen, o capítulo de Rowland & Kjos e um exemplo resolvido passo a passo de livro-texto.
- O livro Sbárbaro, D.; del Villar, R. (eds.), *Advanced Control and Supervision of Mineral Processing Plants*, Springer, 2010 (e-ISBN 978-1-84996-106-6), **não traz equação de potência de moinho de bolas**. Traz só o modelo empírico de Austin para moinho SAG (eq. 5.22, p. 223), com k e A experimentais e sem valor.

### Simplificações e hipóteses

| Item | Valor | Origem |
|---|---|---|
| Densidade verdadeira das bolas ρ_b | 7,8 t/m³. Dá 0,6·7,8 = 4,68 t/m³ aparente, perto dos 4,7 implícitos na Tabela 1 de Rogers et al. e dos 4,6 da AusIMM. | D |
| Tipo de descarga | não modelado pela Eq. (6) | C |
| L/D padrão de `size_mill` | 1,5 | D |
| Enchimento padrão J | 0,35 | D |
| Fração da velocidade crítica padrão | 0,75 | D |
| Diâmetro interno máximo de um moinho (`SINGLE_MILL_MAX_DIAMETER_M`) | 6,0 m. Escolha conservadora, abaixo do "diâmetro crítico" de 6,4 m que Arbiter & Harris (1984, Tabela 6) estimam por escoamento da polpa, sem alegar grande precisão. Acima dele, a potência se divide igualmente entre n moinhos iguais. | D |

### Cálculo manual de verificação (independente)

Entradas: D = 4,0 m, L = 6,0 m, J = 0,35, φ_c = 0,75, ρ_b = 7,8 t/m³.

| Passo | Expressão | Valor |
|---|---|---|
| 1 | J·(1 − 0,937·J) = 0,35 · 0,67205 | 0,235217 |
| 2 | 2^(9 − 7,5) = 2^1,5 | 2,828427 |
| 3 | φ_c·(1 − 0,1/2,828427) = 0,75 · 0,964645 | 0,723483 |
| 4 | D^2,3 = exp(2,3 · ln 4) | 24,25147 |
| 5 | 7,33 · 0,235217 · 0,723483 · 7,8 · 6,0 | 58,3778 |
| 6 | P = 58,3778 · 24,25147 | **1415,75 kW** |

`test_power_matches_independent_hand_calculation` exige esse valor com tolerância relativa de 0,01 %.

### Dimensionamento (`size_mill`)

1. Dada a potência requerida P, busca-se D por `scipy.optimize.brentq` em P(D, L = (L/D)·D) = P/n. A potência cresce com D^3,3, então a raiz é única.
2. O número de moinhos é n = ⌈P / P(D_máx)⌉, com D_máx = 6,0 m (hipótese D).
3. `diameter_m` e `length_m` são de cada moinho. `absorbed_power_kw` é a potência total dos n moinhos. O circuito exportado (`project`) representa os n moinhos como um único moinho HF equivalente, com a potência somada; com n > 1 o resultado traz essa nota em `experimental`.
4. O resultado é **experimental**. A constante `coreminer.design.mill.EXPERIMENTAL` traz o texto que as etapas seguintes acrescentam a `DesignResult.experimental`.

## Faixa de potência da busca (`SPECIFIC_ENERGY_RANGE_KWH_T`)

Sem `max_mill_power_kw`, a busca procura a potência entre 1,8 e 18 kWh/t vezes a alimentação nova de sólidos (hipótese de projeto, origem D). A faixa não usa o Wi, porque a energia do modelo HF não depende dele: minério de Wi 5 e de Wi 12 têm a mesma faixa e o mesmo projeto. O teto de 18 kWh/t é cerca de 1,7 vezes a energia HF achada no caso sintético (10,59 kWh/t) e dá nele a mesma faixa de antes (180 a 1800 kW a 100 t/h). Um alvo bem mais fino ou outra cinética pode precisar de mais: o diagnóstico `power_range` avisa quando o melhor ponto fica no teto, e `max_mill_power_kw` substitui o teto. A faixa aparece em `experimental` quando não há limite pedido.

## Limite de carga circulante (`max_circulating_load_percent`)

A carga circulante é a razão, em %, entre os sólidos do underflow do ciclone e os sólidos da alimentação nova. O projeto a trata como um **limite máximo**: rejeita qualquer ponto acima dele. Campo ausente ou `null` significa o padrão de 400 %, uma hipótese de projeto (origem D) sem fonte de literatura. Qualquer número informado, inclusive 400, é tratado como definido pelo usuário. O valor precisa ser maior que 0 e no máximo 2000 %, um teto que só barra erro de digitação. O resultado, o diagnóstico e a memória de cálculo mostram a origem como "hipótese, origem D" ou "definido pelo usuário".

## Método de busca (`search_method`)

A busca do ponto de operação pode usar cinco métodos: `differential_evolution` (padrão), `direct`, `shgo`, `dual_annealing` e `bayesian` (experimental). Todos têm o mesmo orçamento de simulações, popsize × 3 × (maxiter + 1). `direct` e `shgo` são determinísticos e ignoram a semente. O que cada método faz, quando escolher cada um e um benchmark medido estão em [Métodos de busca](metodos_de_busca.md).

## Energia mínima e limites da entrada

A energia específica do resultado é a melhor achada pelo método e pelo orçamento usados, não um mínimo global provado (no orçamento padrão, `shgo` deu 9,41 e `differential_evolution` 9,86 kWh/t no mesmo caso); o resultado traz essa nota em `experimental`. A requisição recusa, antes de qualquer busca: Wi acima de 100 kWh/t (teto que só barra erro de digitação, origem D), alimentação cuja soma não é finita e `seed` negativa.

## Endpoint da API

`POST /api/design/grinding` recebe um `DesignRequest` e devolve o `DesignResult` mais `memory` (a memória de cálculo). A chamada é síncrona e pode levar de segundos a minutos conforme o `search_method` (o `bayesian` é o mais lento). Nesta etapa não há cancelamento nem indicação de progresso. Requisição inválida volta com o formato de erro dos demais endpoints (422 de validação do FastAPI). Projeto inviável ou sem necessidade de moagem volta com 200, `project` nulo e o motivo em `status` e `diagnosis`.

## Benchmarks sintéticos (`tests/test_design_benchmarks.py`)

Os benchmarks cobrem os critérios de aceitação 1 a 7 do spec com um **caso sintético**, não com dados de planta: alimentação de 6 classes (100 t/h, F80 = 1000 µm exatos), Wi 12 kWh/t informado com origem E, P80 alvo 150 µm e cinética de moinho de exemplo (origem D).

- Bond à mão para o caso: W = 10·12·(1/√150 − 1/√1000) = 6,003 kWh/t.
- Com o orçamento curto dos testes (popsize 5, maxiter 8, semente 0) o projeto deu 10,59 kWh/t, ou seja, **1,76 vezes a energia de Bond**, dentro da faixa de sanidade de 0,5 a 2,0 (hipótese D, não afrouxada). Sobra cerca de 12 % até o limite superior. A energia do modelo HF não depende do Wi, então essa razão é propriedade do caso sintético, não validação.
- Inviabilidade: alvo de 5 µm (abaixo da malha) recusado sem simular; limite de 100 kW contra os 600 kW de Bond diagnosticado como restrição de potência.
- Reprodutibilidade: a mesma entrada com a mesma semente dá resultado idêntico, também pela API; `direct` dá o mesmo resultado com sementes diferentes.
- O projeto exportado reabre (JSON) e simula com o mesmo P80, pelo núcleo e por `POST /api/design/grinding` seguido de `POST /api/simulate`.
