# Registro de fontes de custo

| ID | Fonte | Acesso | Licença | Uso no CoreMiner |
|---|---|---|---|---|
| CAMM-1991 | Camm, T.W., 1991. *Simplified cost models for prefeasibility mineral evaluations*. U.S. Bureau of Mines IC 9298, 35 p. NTIS PB92-157866. Sem DOI localizado. | PDF escaneado em [CDC Stacks](https://stacks.cdc.gov/view/cdc/206285). O servidor do USGS recusou leitura automática (403). | Publicação de órgão federal dos EUA; status de domínio público **não verificado**. Só equações e coeficientes são usados; o texto não é redistribuído. | `plant/parametric.py`, nível 4 (paramétrico). |

## CAMM-1991: o que foi extraído e conferido
- Tabelas 23 a 26 (pp. 21 a 24), linha "Total": capital e OPEX de flotação (1, 2 e 3 produtos) e gravimetria. Conferidos em imagem ampliada do PDF.
- Tabela 2 (p. 5): índice Marshall & Swift de mineração/beneficiamento, 1989 = 911,9.
- Base: dólares médios de 1989. Capital inclui frete de 7,5%, engenharia, gerenciamento da construção, imposto de venda de 6% e capital de giro de 2 meses.

## Limitações
- Calibrado para o deserto do sudoeste dos EUA e para minérios de metais base ou ouro; não para minério de ferro nem para outra região.
- Faixas de validade: flotação 500 a 40.000 st/d; gravimetria 100 a 1.000 st/d. Fora delas o código recusa.
- Os coeficientes saíram de leitura visual de um escaneado. O teste de conta manual confere o total de capital de `flot1`, mas as demais linhas devem ser revisadas por quem tiver o relatório em mãos.
- O índice de 1990 (940,1) foi lido só em resolução normal e não é usado. O índice da data-alvo deve ser informado pelo usuário.
