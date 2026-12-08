# Britagem e prensa de rolos

## Britador, `comminution.whiten_crusher`

    p = (I − C) (I − B·C)⁻¹ f

Classificação: `C = 0` abaixo de K1, `C = 1` acima de K2 e, entre eles, `C = 1 − ((K2 − d)/(K2 − K1))^K3`.

Quebra acumulada, com `x` a razão entre a abertura de destino e a abertura inferior da classe que quebrou:

    B(x) = φ · x^γ + (1 − φ) · x^β

- **Hipóteses:** K1, K2 e a quebra não variam com a vazão nem com a abertura; mesma quebra para todas as espécies; sem capacidade nem potência.
- **Faixa de uso:** K1 < K2. O fundo não é britado.
- **Verificação:** conta à mão em `tests/test_iron_ore.py`.
- **Fontes:**
  - Matriz e classificação: **conferida** em [MetDynamics](https://wiki.metdynamics.com.au/view/Crusher_(Whiten)) e [SysCAD](https://help.syscad.net/Crusher_2_Model_Theory).
  - Quebra: **parcial**. O SysCAD chama de "Austin" uma forma em que o segundo termo usa a abertura vizinha (`D_{j+1}`), e chama de "Reid-Stewart" a forma com a mesma abertura nos dois termos, que é a usada aqui. O artigo de Austin não foi consultado.

## Prensa de rolos, `comminution.hpgr`

Produto = `(1 − e)` · britador(K1, K2) + `e` · britador(a·K1, a·K2), com `e` a fração de borda e `a` o fator das bordas.

Indicadores: capacidade `Q = 3600 · L · s · U · ρ` (t/h), potência = energia específica · vazão, e `ṁ = Q / (D · L · U)`.

- **Hipóteses:** a energia específica **não altera a granulometria**.
- **Faixa de uso:** K1, K2 e a quebra precisam corresponder à energia informada.
- **Fontes:** capacidade **conferida** em [Pamparana et al., 2022](https://www.mdpi.com/2075-163X/12/11/1377) (`ṁ` é descrita em texto, sem equação). Usar um britador de Whiten por zona é suposição deste projeto.
