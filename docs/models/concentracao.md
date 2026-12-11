# Concentração

## Gravítico / espiral, `concentration.gravity`

Fração de cada espécie ao concentrado, pela densidade `ρ`:

    R = 1 / (1 + exp(ln3 · (ρ50 − ρ) / Ep))

Em `ρ50 ± Ep` a fração é 75% e 25%.

- **Hipóteses:** não depende do tamanho; sem partículas mistas.
- **Faixa de uso:** minérios bem liberados, em faixa de tamanho estreita.
- **Fonte:** **parcial**. [911metallurgist](https://www.911metallurgist.com/blog/tromp-curve-example-partition-curve/) define apenas o Ep; a forma logística é escolha deste projeto.

## Flotação, `concentration.flotation` e `concentration.flotation_cell`

    R = 1 − (1 + k·τ)^(−N)
    total à espuma = R + (1 − R) · arraste · Rw

Com volume de célula informado, `τ = V · (1 − ar) / vazão de polpa que entra no banco`.

- **Hipóteses:** `k` constante por espécie; células iguais e perfeitamente misturadas; a mesma vazão em todas.
- **Faixa de uso e alertas:** `k` vale para o minério, o reagente e a granulometria em que foi medido. Emite avisos quando `P80` da alimentação ultrapassar `212 µm` (limite prático de flotabilidade de partículas grossas) ou quando `% sólidos` ficar fora de `15–55%`.
- **Fonte:** **não confirmada**. O link antes citado como [Yianatos, 2007](https://www.scribd.com/document/428757777/Yianatos-2007) mostra só uma prévia, com outro título e sem equações.

## Separador magnético e por recuperação, `concentration.magnetic` e `beneficiation.species_split`

Cada espécie se divide pela recuperação informada. Não prevê desempenho. Sem fonte: é um balanço.

## Blocos em paralelo

Espirais, magnéticos e linhas de flotação: alimentação dividida igualmente por N.
