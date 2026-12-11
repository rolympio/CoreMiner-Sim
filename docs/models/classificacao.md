# Classificação

Curva usada por ciclones e peneiras. Fração ao produto grosso:

    E(d) = Rw + (1 − Rw) · (1 − exp(−ln2 · (d / d50c)^m))

`Rw` é a fração da água que vai com o grosso.

- **Hipótese comum:** a mesma curva para todas as espécies (sem efeito de densidade).
- **Fonte da forma da curva:** não consultada.

## Hidrociclone por curva, `grinding.partition_cyclone`

`d50c`, `m` e `Rw` informados.

## Peneira vibratória, `classification.screen`

Mesma curva, com `d50c`, `m` e `Rw` informados. Não calcula área nem eficiência a partir da carga.

## Hidrociclone de Plitt, `grinding.plitt_cyclone`

Dimensões em cm, `Q` em L/min, `Cv` em % de sólidos em volume, densidades em t/m³:

    d50c = F1 · 50,5 Dc^0,46 Di^0,6 Do^1,21 e^(0,063 Cv) / (Du^0,71 h^0,38 Q^0,45 (ρs − 1)^0,5)     [µm]
    ΔP   = F4 · 1,88 Q^1,78 e^(0,0055 Cv) / (Dc^0,37 Di^0,94 h^0,28 (Du² + Do²)^0,87)              [kPa]
    S    = F2 · 1,9 (Du/Do)^3,31 h^0,54 (Du² + Do²)^0,36 e^(0,0054 Cv) / (H^0,24 Dc^1,11)
    Rv   = S / (1 + S)
    m    = F3 · 1,94 e^(−1,58 Rv) (Dc² h / Q)^0,15

`H = ΔP / (g · ρ da polpa)`.

- **Aproximações deste projeto:** a fração de água ao underflow é `Rv`; `ρs` é a densidade efetiva dos sólidos (`massa / volume`, isto é, média harmônica ponderada pela massa via `Stream.solids_density_t_m3`). Viscosidade não é considerada.
- **Faixa de uso e alertas:** entrada, vortex e ápex menores que o ciclone; polpa com sólidos mais densos que a água. Emite avisos operacionais para pressão fora de `30–250 kPa`, `Cv` da alimentação > `40%` ou `Cv` do underflow > `50%` (risco de *roping*). As correlações são empíricas: calibre F1 a F3.
- **Indicadores:** pressão, `d50c`, `d50 efetivo` (não corrigido, definido quando `Rw < 0,5`), nitidez `m`, água ao underflow (`%`), `% sólidos` e `Cv` no underflow.
- **Verificação:** regressão em `tests/test_grinding.py` (recalcula as mesmas equações; **não é referência independente**).
- **Fontes:** as cinco equações foram **conferidas** no [SysCAD](https://help.syscad.net/Cyclone). A página se contradiz sobre `Q` na nitidez: a lista de variáveis diz vazão por ciclone e a premissa 3 diz vazão total. O código usa a vazão por ciclone. O artigo de Plitt (1976) não foi consultado.

## Blocos em paralelo

Bateria de ciclones e conjunto de peneiras: a alimentação é dividida igualmente por N, o modelo individual é aplicado e as saídas são somadas. Não há má distribuição entre unidades.
