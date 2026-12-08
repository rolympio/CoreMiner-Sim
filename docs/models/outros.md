# Desaguamento, pelotamento e fluxo

## Espessador / filtro, `dewatering.thickener`

Recuperação de sólidos e % de sólidos informadas; a água vem do balanço. Recusa pedir mais água do que entra. Não dimensiona área.

## Disco de pelotamento, `pelletizing.balling_disc`

Descarga Rosin-Rammler `1 − exp(−(a/d63)^n)`, **independente da alimentação**. Não prevê crescimento: `d63` e `n` vêm de peneiramento da descarga real. Fonte não consultada.

## Peneira de rolos, `pelletizing.roller_screen`

Dois cortes com a curva de [classificação](classificacao.md), sem desvio de água. A umidade é igual nos três produtos.

## Fluxo

`core.mixer` soma correntes; `core.splitter` divide sólidos e água na mesma fração; `custom.separator` aplica a distribuição informada. São balanços de massa.
