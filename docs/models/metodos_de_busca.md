# Métodos de busca do projeto inverso de moagem

Este texto explica, para quem projeta circuitos (e não é especialista em otimização), os cinco métodos de busca que o projeto inverso de moagem (`design_grinding`) oferece. Também diz quando usar cada um. A escolha é feita pelo campo `search_method` da requisição (`DesignRequest`). O padrão é `differential_evolution`, o mesmo comportamento de antes da opção existir.

Voltar para o [projeto inverso](projeto_inverso.md).

## 1. Qual é o problema que a busca resolve

O projeto inverso procura o ponto de operação do circuito fechado moinho de bolas + hidrociclone que atinge o P80 pedido com a **menor energia específica** (kWh/t).

- **Três variáveis de decisão**, cada uma numa faixa:
  - potência do moinho (kW), de 1,8 a 18 kWh/t vezes a alimentação nova de sólidos (hipótese D, independente do Wi), ou até o limite pedido (`max_mill_power_kw`). As tabelas abaixo foram medidas com a faixa anterior (0,3 a 3 vezes a potência de Bond, 180,1 a 1801 kW no caso); a faixa atual no caso é 180 a 1800 kW (0,05 % menor) e as tabelas não foram medidas de novo;
  - corte do ciclone, d50c (µm), de 0,5 a 3 vezes o P80 alvo;
  - sólidos na alimentação do ciclone (% em massa), de 30 % a 60 %.
- **Simulador caro no laço.** Cada ponto avaliado é uma simulação completa do circuito com reciclo (cerca de 0,06 s numa máquina de mesa). Não há fórmula do P80 em função das variáveis: o método só "vê" o número que a simulação devolve.
- **Restrição dura de P80.** Um ponto só é aceito se o P80 do overflow ficar dentro da tolerância (±2 % por padrão). A busca usa uma penalidade para se orientar: pontos fora da tolerância custam mais que qualquer ponto dentro. Mas quem decide se o ponto vale é a simulação (`_check`), nunca a penalidade. A restrição não é trocada por energia em nenhum método.
- **O ótimo fica na fronteira.** Com o corte fixo, mais potência dá produto mais fino. A energia mínima, então, fica onde o P80 encosta na tolerância e, quase sempre, onde a carga circulante encosta no limite (400 % por padrão). Por isso a função a minimizar tem "paredes": a poucos kW do ótimo o ponto vira inviável e a penalidade salta.
- **Depois da busca** vêm dois passos que não mudam com o método escolhido:
  1. refino da potência por `brentq`, para pôr o P80 exatamente no alvo;
  2. confirmação com a bateria de hidrociclones de Plitt dimensionada.

  O método de busca só escolhe **de onde** esses passos partem.

## 2. Método global e método local, em palavras simples

- Um **método local** parte de um ponto e desce a ladeira mais próxima. É rápido, mas para no primeiro vale que encontrar, que pode não ser o mais fundo.
- Um **método global** espalha avaliações pelo espaço todo antes de se concentrar. Gasta mais simulações, mas tem mais chance de achar o vale mais fundo.

Os cinco métodos daqui são globais. Dois deles (SHGO e dual annealing) também fazem buscas locais a partir dos melhores pontos que encontram.

## 3. Orçamento: quantas simulações cada método pode gastar

Todos os métodos recebem o mesmo orçamento de avaliações da busca, para que a comparação seja justa:

**N = popsize × 3 × (maxiter + 1)**

- `popsize` e `maxiter` são os argumentos de `design_grinding`. O padrão (8 e 25) dá **N = 624** simulações; os testes rápidos usam 5 e 8, que dão **N = 135**.
- **Hoje o orçamento é fixo em 624 avaliações quando se usa a API/requisição; só chamando `design_grinding` diretamente (`popsize`/`maxiter`) ele muda. Por isso, para quem usa a requisição, a alternativa real a "mais orçamento" é trocar de método.**
- Esse N é o número máximo de avaliações da `differential_evolution` sem polimento, como diz a documentação da SciPy: `(maxiter + 1) * popsize * N`, com N = 3 variáveis.
- Para os outros quatro métodos, o orçamento é **cumprido à força**: a avaliação de número N + 1 interrompe a busca. Isso é preciso porque o DIRECT e o SHGO, se dependerem só das próprias opções (`maxfun`, `maxfev`), passam do limite. Num teste, o SHGO gastou 233 avaliações quando lhe pedimos 40.
- A `differential_evolution` pode parar antes de N, quando a população converge (critério `tol` da SciPy).
- O número de avaliações realmente usado fica no resultado (`search["evaluations"]`) e na memória de cálculo, junto com o orçamento (`search["evaluation_budget"]`).
- A confirmação com Plitt tem orçamento próprio (`max_confirm_simulations`), igual para todos os métodos.

## 4. Os cinco métodos

### 4.1 `differential_evolution` (padrão)

- **Ideia.** É um método evolutivo, da mesma família dos algoritmos genéticos. Mantém uma "população" de pontos (popsize × 3 = 24 no padrão). A cada geração, cria pontos novos combinando diferenças entre pontos da população e fica com o melhor de cada par. A estratégia é a padrão da SciPy, `best1bin`, sem polimento final (`polish=False`).
- **Pontos fortes.** É robusto a funções com paredes e saltos, como esta. É o método mais usado e testado neste projeto: todos os testes de projeto o usam.
- **Pontos fracos.** Precisa de muitas avaliações. Com orçamento curto, o resultado varia de semente para semente.
- **Semente.** Usa `seed`. Com a mesma semente, o resultado se repete; com outra, pode mudar.
- **Custo.** Até N avaliações (624 no padrão).
- **Quando escolher.** Quase sempre. É a escolha segura.
- **Como ajustar.** Aumente `popsize` (população maior, exploração mais larga) ou `maxiter` (mais gerações). Se o resultado mudar muito com a semente, o orçamento está curto. Atenção: pela API/requisição o orçamento é fixo em 624 avaliações; só chamando `design_grinding` diretamente (`popsize`/`maxiter`) ele muda; pela requisição, a alternativa é trocar de método.

### 4.2 `direct` (DIRECT)

- **Ideia.** "DIviding RECTangles". O método normaliza as faixas num cubo, avalia o centro e divide o cubo em caixas cada vez menores. A cada passo escolhe para dividir as caixas que podem conter o mínimo, seja porque o valor no centro é baixo, seja porque a caixa ainda é grande. Usa a variante padrão da SciPy, DIRECT_L (`locally_biased=True`), que privilegia refinar perto do melhor ponto.
- **Pontos fortes.** É **determinístico**: sempre dá o mesmo resultado para a mesma entrada. Não tem parâmetros para ajustar além do orçamento. Varre o espaço de forma sistemática.
- **Pontos fracos.** Os primeiros pontos ficam nos centros e nas bordas das caixas, numa grade. Se o ótimo estiver numa fronteira estreita (como aqui), ele precisa de muitas divisões para chegar perto.
- **Semente.** **Ignora** a semente.
- **Custo.** Até N avaliações.
- **Quando escolher.** Quando você quer um resultado reprodutível sem discutir sementes, por exemplo num relatório ou numa auditoria.
- **Como ajustar.** Só pelo orçamento (pela API/requisição o orçamento é fixo em 624 avaliações; só chamando `design_grinding` diretamente (`popsize`/`maxiter`) ele muda).
- **Riscos conhecidos.** A variante DIRECT_L pode se fixar numa região cedo. A documentação da SciPy recomenda `locally_biased=False` para problemas com muitos mínimos locais. Essa opção não está exposta aqui.

### 4.3 `shgo` (Simplicial Homology Global Optimization)

- **Ideia.** Amostra o espaço com uma malha de simplexos (triângulos em 2-D, tetraedros em 3-D), identifica as regiões que parecem conter mínimos e roda uma busca local a partir de cada uma. Aqui usa a amostragem padrão da SciPy (`simplicial`). Segundo a documentação da SciPy, essa é a amostragem que garante convergência ao mínimo global em tempo finito.
- **Busca local.** Usa Powell, um método sem derivadas (ver a seção 4.6). O padrão da SciPy estima a derivada por diferenças finitas, com passos da ordem de 10⁻⁸. Sobre o simulador iterativo e a penalidade, isso reavaliava o mesmo ponto muitas vezes: num teste com 135 avaliações, a busca ficou presa repetindo praticamente o mesmo ponto, perto de 1757 kW, longe do ótimo. Com Powell e o orçamento padrão, a energia obtida foi 9,41 kWh/t, contra 10,21 kWh/t com o padrão da SciPy (uma única medição, neste caso sintético).
- **Pontos fortes.** É **determinístico**. Tem garantia teórica de convergência (com orçamento suficiente).
- **Pontos fracos.** Gasta o começo do orçamento montando a malha e nas primeiras buscas locais. **Com 135 avaliações (orçamento dos testes rápidos), não achou projeto confirmável no caso sintético.** Precisa do orçamento padrão ou maior; pela API/requisição o orçamento é sempre o padrão (624 avaliações), e um maior só chamando `design_grinding` diretamente.
- **Semente.** **Ignora** a semente.
- **Custo.** Até N avaliações. Pode terminar antes, se considerar que convergiu.
- **Quando escolher.** Quando quer um resultado determinístico e pode pagar o orçamento padrão inteiro.
- **Como ajustar.** Só pelo orçamento (pela API/requisição o orçamento é fixo em 624 avaliações; só chamando `design_grinding` diretamente (`popsize`/`maxiter`) ele muda).

### 4.4 `dual_annealing` (recozimento duplo)

- **Ideia.** Inspira-se no recozimento de metais. Uma "temperatura" artificial começa alta, e o método aceita saltar para pontos piores para escapar de vales. Ela cai aos poucos, e o método passa a aceitar só melhorias. A SciPy combina esse recozimento generalizado com buscas locais a partir dos pontos aceitos.
- **Busca local.** Powell, pelo mesmo motivo do SHGO. A comparação medida está na seção 4.6.
- **Pontos fortes.** Explora bem no começo e refina no fim.
- **Pontos fracos.** O resultado depende da semente. Os parâmetros de temperatura são os padrões da SciPy e não foram ajustados para este problema.
- **Semente.** Usa `seed` (passada como `rng` à SciPy).
- **Custo.** Até N avaliações.
- **Quando escolher.** Como segunda opinião estocástica ao lado da `differential_evolution`.
- **Como ajustar.** Pela semente; e pelo orçamento só onde for possível (pela API/requisição o orçamento é fixo em 624 avaliações; só chamando `design_grinding` diretamente (`popsize`/`maxiter`) ele muda).

### 4.5 `bayesian` (otimização bayesiana) — experimental

- **Ideia.** Em vez de só avaliar pontos, o método aprende um **modelo substituto** barato da função a partir dos pontos já simulados. Esse modelo é um *processo gaussiano*, que dá, para cada ponto ainda não simulado, um valor previsto e uma incerteza. O próximo ponto a simular é o que tem a maior **melhoria esperada** (*expected improvement*): previsão boa, incerteza grande, ou as duas coisas. Assim cada simulação é escolhida com cuidado.
- **Implementação.** É própria deste projeto, só com NumPy e SciPy, sem biblioteca nova:
  - as variáveis são escaladas para o cubo [0, 1]³;
  - o núcleo é Matérn 5/2, isotrópico, com o comprimento de correlação escolhido a cada passo por máxima verossimilhança numa lista fixa (0,05 a 1,0);
  - o ruído numérico (*nugget*) é 10⁻⁶;
  - o começo é um hipercubo latino de 8 pontos (`scipy.stats.qmc.LatinHypercube`);
  - a cada passo, a melhoria esperada é avaliada em 2000 pontos sorteados mais 500 em volta do melhor ponto, e o melhor candidato é polido com L-BFGS-B.

  Antes do ajuste, os valores passam por `log1p` relativo à mediana. Sem isso, as penalidades dos pontos inviáveis (milhares de vezes maiores) dominariam o modelo.
- **Pontos fortes (em tese, não confirmados aqui).** A ideia do método é gastar poucas simulações, escolhendo cada uma pelo modelo. Numa função de teste suave (quadrática em 3 variáveis), com 40 avaliações, o teste exige valor < 10⁻³ e cada variável a menos de 4 % da sua faixa do mínimo; numa medição, o erro ficou em cerca de 0,01 % da faixa. **Neste benchmark ele não se mostrou melhor:** com 135 avaliações foi o pior em energia média (10,85 a 12,67 kWh/t, média 11,92, contra 10,61 da `differential_evolution` e 10,80 do `dual_annealing`) e cerca de 2 vezes mais lento que os outros; com 624, ficou no meio em energia e cerca de 8 vezes mais lento. A hipótese de que ele compensa quando cada simulação é muito cara **não foi testada** aqui: só houve o simulador deste caso, de cerca de 0,06 s por simulação.
- **Pontos fracos.**
  - A conta do modelo cresce com o cubo do número de pontos. Com centenas de pontos, o próprio método passa a custar mais que as simulações.
  - O processo gaussiano supõe uma função contínua, e esta tem paredes (inviabilidade); a transformação `log1p` só atenua isso.
  - **É experimental:** não foi comparado com uma biblioteca de referência. Quando escolhido, o resultado traz essa nota na lista `experimental`.
- **Semente.** Usa `seed` (hipercubo latino e candidatos sorteados).
- **Custo.** Até N avaliações, mais o tempo do modelo (ver o benchmark).
- **Quando escolher.** Por ora, só para experimentar ou comparar. Não como escolha padrão, nem como atalho para orçamento pequeno: neste caso, com orçamento pequeno, foi o pior em média.
- **Como ajustar.** Pela semente; e pelo orçamento só onde for possível (pela API/requisição o orçamento é fixo em 624 avaliações; só chamando `design_grinding` diretamente (`popsize`/`maxiter`) ele muda). Os parâmetros internos são constantes em `coreminer/design/search.py`.

### 4.6 Por que Powell, e por que sem limites, na busca local do SHGO e do dual annealing

O SHGO e o dual annealing chamam `scipy.optimize.minimize` para as buscas locais. Testamos três configurações no caso sintético, com as sementes 0, 1 e 2 (o SHGO roda uma vez só, porque ignora a semente). A tabela mostra a energia específica em kWh/t; "inviável" quer dizer que não houve projeto confirmado.

| Busca local | Orçamento | SHGO | dual annealing, semente 0 / 1 / 2 |
|---|---|---|---|
| Padrão da SciPy (gradiente por diferenças finitas) | 135 | inviável | 12,03 / inviável / inviável |
| Padrão da SciPy | 624 | 10,21 | 9,33 / 10,96 / inviável |
| Powell com as faixas como limites | 135 | inviável | 12,39 / inviável / inviável |
| Powell com as faixas como limites | 624 | 9,41 | 10,39 / 11,03 / 10,45 |
| **Powell sem limites (escolhido)** | 135 | inviável | 11,46 / 10,89 / 10,04 |
| **Powell sem limites (escolhido)** | 624 | 9,41 | 9,49 / 9,46 / 10,04 |

"Sem limites" não quer dizer que o simulador recebe pontos fora das faixas. Antes de cada simulação, o ponto proposto é recortado para dentro das faixas, qualquer que seja o método. Quando o Powell tenta passar da fronteira, a simulação acontece **na** fronteira. Como o ótimo deste problema fica na fronteira (carga circulante no limite), isso ajuda.

Ressalvas:
- São 2 orçamentos × 3 sementes num único caso, e nenhuma configuração foi testada em outro.
- O recorte cria uma região plana fora das faixas, que o Powell "vê" sem saber que é artificial.

Cada configuração foi medida uma vez, numa máquina, em 14/12/2026. O benchmark da seção 7 usa a configuração escolhida.

## 5. Como escolher

| Situação | Método sugerido | Por quê |
|---|---|---|
| Uso normal | `differential_evolution` | Padrão, robusto, o mais testado |
| Relatório ou auditoria que deve se repetir sem discutir semente | `direct` | Determinístico, sem parâmetros |
| Determinístico com garantia teórica, podendo pagar o orçamento padrão | `shgo` | Determinístico; fraco com orçamento curto |
| Segunda opinião estocástica | `dual_annealing` | Outro mecanismo de exploração |
| Experimentar a busca bayesiana | `bayesian` | Experimental; neste benchmark não foi melhor que os outros e foi o mais lento |
| A busca "não achou ponto viável" e o diagnóstico fala em orçamento | outro método (pela API/requisição o orçamento é fixo em 624 avaliações) | Ver o diagnóstico SEARCH_BUDGET |

Regra prática: se dois métodos diferentes chegam a energias parecidas, o resultado é confiável. Se divergirem muito, compare com um terceiro método; aumentar o orçamento só é possível chamando `design_grinding` diretamente (`popsize`/`maxiter`), porque pela API/requisição ele é fixo em 624 avaliações.

## 6. Determinismo e reprodutibilidade

- **Determinísticos (`direct`, `shgo`):** a mesma requisição dá o mesmo resultado, com qualquer `seed`. A memória de cálculo registra "semente ignorada (método determinístico)" e `seed_used: false`.
- **Estocásticos (`differential_evolution`, `dual_annealing`, `bayesian`):** a mesma requisição **com a mesma semente** dá o mesmo resultado. Outra semente pode dar outro ponto, mas sempre dentro da tolerância de P80, quando há projeto viável.
- A memória de cálculo guarda tudo o que é preciso para repetir a busca: método, semente, se ela foi usada, `popsize`, `maxiter`, orçamento e avaliações usadas. Também guarda as versões do software e da SciPy.
- "O mesmo resultado" vale para a mesma versão do código e da SciPy. Uma versão nova da SciPy pode mudar a sequência de pontos.

## 7. Benchmark medido

Medido em 14/12/2026 com `uv run python scripts/bench_search_methods.py` (orçamento padrão, 624 avaliações) e `... 5 8` (orçamento dos testes rápidos, 135).

- **Máquina:** Intel64 Family 6 Model 186 (Windows 11), Python 3.12.10, SciPy 1.18.1.
- **Caso:** o mesmo dos testes. Alimentação de 100 t/h com F80 de 1000 µm, Wi de 12 kWh/t (origem D), P80 alvo de 150 µm ± 2 % e limite de carga circulante de 400 %.
- **Rodadas:** os métodos estocásticos rodaram com as sementes 0, 1 e 2; o `direct` e o `shgo`, uma vez.
- **Bond:** a estimativa de referência é 6,0 kWh/t. A energia do projeto é maior; a hipótese (não medida) é que a diferença venha do limite de carga circulante e da cinética de exemplo.

**Os tempos dependem da máquina.** Servem só para comparar os métodos entre si.

**As buscas locais do `shgo` e do `dual_annealing` foram ajustadas neste mesmo caso.** A escolha de Powell sem limites (seção 4.6) foi feita medindo aqui, então a posição desses dois métodos na tabela é otimista.

**Orçamento padrão (624 avaliações)**

| Método | Semente | Avaliações | Simulações na confirmação | Tempo (s) | P80 (µm) | Energia (kWh/t) | Carga circ. (%) | Status |
|---|---|---|---|---|---|---|---|---|
| differential_evolution | 0 | 624 | 11 | 31,5 | 147,2 | 9,861 | 353 | ok |
| differential_evolution | 1 | 624 | 15 | 29,6 | 150,0 | 9,855 | 316 | ok |
| differential_evolution | 2 | 624 | 10 | 26,8 | 147,6 | 9,917 | 337 | ok |
| direct | — | 624 | 3 | 18,9 | 149,8 | 10,806 | 236 | ok |
| shgo | — | 624 | 6 | 25,9 | 149,9 | 9,409 | 382 | ok |
| dual_annealing | 0 | 624 | 6 | 27,5 | 149,7 | 9,485 | 369 | ok |
| dual_annealing | 1 | 624 | 6 | 29,4 | 149,6 | 9,456 | 378 | ok |
| dual_annealing | 2 | 624 | 10 | 21,9 | 149,8 | 10,040 | 295 | ok |
| bayesian | 0 | 624 | 6 | 212,0 | 148,0 | 9,649 | 373 | ok |
| bayesian | 1 | 624 | 8 | 220,5 | 147,4 | 9,732 | 370 | ok |
| bayesian | 2 | 624 | 6 | 239,6 | 147,6 | 9,722 | 366 | ok |

**Orçamento curto (135 avaliações)**

| Método | Semente | Avaliações | Simulações na confirmação | Tempo (s) | P80 (µm) | Energia (kWh/t) | Carga circ. (%) | Status |
|---|---|---|---|---|---|---|---|---|
| differential_evolution | 0 | 135 | 7 | 7,2 | 150,4 | 10,598 | 252 | ok |
| differential_evolution | 1 | 135 | 1 | 6,3 | 147,5 | 11,696 | 200 | ok |
| differential_evolution | 2 | 135 | 2 | 5,8 | 149,4 | 9,547 | 365 | ok |
| direct | — | 135 | 3 | 5,5 | 149,8 | 10,839 | 234 | ok |
| shgo | — | 135 | 0 | 5,9 | — | — | — | **inviável** |
| dual_annealing | 0 | 135 | 1 | 5,2 | 147,8 | 11,464 | 208 | ok |
| dual_annealing | 1 | 135 | 2 | 4,7 | 148,2 | 10,892 | 241 | ok |
| dual_annealing | 2 | 135 | 10 | 5,9 | 149,8 | 10,040 | 295 | ok |
| bayesian | 0 | 135 | 5 | 13,1 | 149,0 | 12,672 | 170 | ok |
| bayesian | 1 | 135 | 5 | 13,6 | 149,5 | 10,848 | 234 | ok |
| bayesian | 2 | 135 | 2 | 13,4 | 147,9 | 12,239 | 181 | ok |

**O que os números dizem (neste caso só):**

- **Com o orçamento padrão, todos os métodos acharam projeto viável.**
  - A menor energia foi a do `shgo` (9,41 kWh/t), seguido do `dual_annealing` (9,46 a 10,04), do `bayesian` (9,65 a 9,73) e da `differential_evolution` (9,86 a 9,92).
  - O `direct` foi o mais rápido (18,9 s) e o pior em energia (10,81).
  - A diferença entre o melhor e o pior método é de cerca de 15 % na energia.
- **Dispersão entre sementes, com o orçamento padrão:**
  - `differential_evolution`: a menor (0,06 kWh/t).
  - `bayesian`: 0,08 kWh/t.
  - `dual_annealing`: 0,58 kWh/t.
- **Com o orçamento curto (135):**
  - O `shgo` **não achou projeto**: nenhum ponto da busca chegou à tolerância de P80 a tempo de ser confirmado.
  - Os outros acharam, mas com energias de 9,5 a 12,7 kWh/t, isto é, mais dispersas e em geral piores.
  - Orçamento curto só serve para testes.
- **A busca bayesiana é cerca de 8 vezes mais lenta** com o orçamento padrão: 210 a 240 s, contra cerca de 30 s. Numa medição separada (semente 0, 624 avaliações), as 625 simulações da busca e do refino somaram 26 s, de um total de 245 s; os outros 219 s são o modelo (processo gaussiano refeito a cada ponto, com centenas de pontos) e a confirmação com Plitt. Na `differential_evolution`, esse resto é de 2,6 s, de um total de 34,8 s. Com 135 avaliações, a diferença é de cerca de 2 vezes. Se ela compensaria com uma simulação muito mais cara não foi testado.
- **O P80 obtido varia dentro da tolerância** (147,2 a 150,4 µm). O projeto aceita qualquer ponto da faixa de ±2 %, não o centra no alvo.
- **Por que a energia menor coincide com carga circulante maior:** o ótimo fica perto do limite de carga circulante (ver a seção 1). Os resultados de energia mais baixa estão com 366 a 382 %.

## 8. Limites honestos

- **Só 3 variáveis.** Todas as conclusões valem para este problema pequeno. Com mais variáveis (vários moinhos, mais equipamentos), o comportamento dos métodos muda. A otimização bayesiana, em particular, piora com a dimensão.
- **Um caso só.** O benchmark é um único caso sintético: alimentação de 6 classes, Wi = 12 kWh/t de origem D e cinética de moinho de exemplo. Não foi validado com dados de planta. Outro minério ou outra malha pode inverter a ordem dos métodos.
- **Poucas sementes.** Três sementes por método estocástico mostram a dispersão, mas não bastam para uma estatística.
- **Tempos dependem da máquina.** Valem só para comparar os métodos entre si, na mesma máquina e na mesma rodada.
- **Ajuste no próprio caso.**
  - Os parâmetros internos de cada método são os padrões da SciPy, exceto a busca local do SHGO e do dual annealing e os parâmetros da busca bayesiana.
  - A busca local do SHGO e do dual annealing (Powell sem limites) foi escolhida medindo neste mesmo caso (seção 4.6). Por isso, a posição desses dois métodos no benchmark é otimista.
  - Os parâmetros da busca bayesiana foram fixados na função de teste quadrática, não neste caso.
- **Orçamento fixo pela API.** Pela requisição e pela API, o orçamento é sempre de 624 avaliações. Só chamando `design_grinding` diretamente (`popsize`/`maxiter`) ele muda.

## 9. Ideia futura (não implementada): eliminar a potência da busca

Com o corte do ciclone e a diluição fixos, o P80 cai de forma monotônica com a potência. Hoje o refino (`_refine`) já usa isso: depois da busca, `brentq` acha a potência que põe o P80 exatamente no alvo.

A mesma ideia pode ser usada **dentro** da busca. Para cada par (d50c, % de sólidos) que o método propõe, `brentq` acharia a potência que dá o P80 alvo, e a energia seria a dessa potência. A busca passaria de 3 para **2 dimensões**, e todo ponto avaliado já estaria sobre a restrição de P80. Sem penalidade para orientar, sobrariam só os pontos inviáveis por carga circulante ou convergência.

O custo é que cada "avaliação" viraria algumas simulações (as iterações do `brentq`, tipicamente 5 a 10). O ganho viria de uma busca muito menor e mais suave. Isso fica registrado aqui como opção. Não foi implementado nem medido.
