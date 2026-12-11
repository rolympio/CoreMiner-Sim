# Moagem

## Moinho de bolas, `grinding.ball_mill_pbm`

Balanço populacional, um misturador perfeito em regime permanente:

    (I + τ (I − B) S) · p = f

`S`: taxa de quebra por classe (1/h). `B`: fração da classe j que vai para a classe i. `τ`: residência (h).

- **Hipóteses:** mesma cinética para todas as espécies; a água passa sem alteração; não prevê potência.
- **Faixa de uso:** `S`, `B` e `τ` valem para o moinho e o minério em que foram ensaiados. O fundo não quebra; cada coluna de `B` soma 1.
- **Verificação:** conta à mão em `tests/test_grinding.py`.
- **Fonte:** não consultada.

## Moinho vertical, `grinding.vertical_mill`

Bond, com fator de energia `f`:

    P/T = f · 10 · Wi · (1/√P80 − 1/√F80)

O produto segue Rosin-Rammler (uniformidade `n`) com esse P80 e nunca fica mais grosso que a alimentação.

- **Hipóteses:** `f` e `n` informados; todas as espécies saem com a mesma distribuição.
- **Faixa de uso e indicadores:** o F80 precisa cair dentro da malha de peneiras. Os indicadores reportam tanto o `P80 de Bond` quanto o `P80 real` da corrente gerada; emite aviso se houver divergência superior a 5% causada pela malha ou pelos finos já presentes na alimentação.
- **Fonte:** equação de Bond, não consultada. A referência para `f` perto de 0,65 em Vertimill ([Colorado School of Mines](https://repository.mines.edu/server/api/core/bitstreams/8ae45210-dce1-40a8-b776-97d206f88aa7/content)) **não abriu** (erro 403): trate o valor como não confirmado.
