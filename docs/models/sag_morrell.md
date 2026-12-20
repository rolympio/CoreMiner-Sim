# SAGM v2 | Comprimento médio das extremidades cônicas

S. Morrell (1996), [Power draw of wet tumbling mills and its relationship to charge dynamics — Part 2, An empirical approach to modelling of mill power draw](https://www.smctesting.com/about/publications/power-draw-of-wet-tumbling-mills-and-its-relationship-to-charge-dynamics-part-2-an-empirical-approach-to-modelling-of-mill-power-draw). Ver a definição após a equação 13, a equação 15 e o passo 4 do exemplo numérico.

O comprimento médio de uma extremidade é Ld = (Lc − L)/2, em metros. Lc é o comprimento interno na linha de centro e L é o comprimento interno da seção cilíndrica. Para Lc = L, Ld = 0. O comprimento efetivo informado pelo fabricante pode seguir outra convenção.

Na versão 1, a semissoma superestimava Ld em L. A versão 2 usa a mesma geometria já usada em Austin. Mudam a potência em vazio e a potência líquida de Morrell. Os relatórios anteriores que utilizam esses indicadores devem ser recalculados. A energia específica continua baseada em Austin.

## Verificação

No passo 4 do artigo, D = 8 m, L = 4 m, Ld = 1 m e velocidade de 72% da crítica dão 322 kW em vazio, arredondados ao kW. O teste usa Lc = 6 m e tolerância de 0,5 kW. Ele verifica apenas esse passo, independente da composição da carga.

Os casos sintéticos de nove classes usam os parâmetros de exemplo, com L = 4 m, enchimento de 28% e velocidade de 75% da crítica. As referências foram calculadas antes da alteração, reescalando a potência em vazio pelo fator (L + 0,667 Ld)^0,82 e a potência líquida pelo comprimento efetivo L + 2,28 Jt (1 − Jt) Ld, com a razão entre os fatores correto e antigo. Tolerância absoluta de 0,00001 kW.

| Lc (m) | Vazio (kW) | Líquida Morrell (kW) |
|---:|---:|---:|
| 4 | 293,685959 | 3849,104227 |
| 5 | 313,618597 | 4070,258359 |
| 6 | 333,276727 | 4291,412492 |

Execute `uv run pytest tests/test_sag_morrell.py tests/test_ch10_benchmarks.py`. A verificação numérica não substitui validação com dados industriais. A mudança exige revisão científica e aprovação do mantenedor antes da integração.
