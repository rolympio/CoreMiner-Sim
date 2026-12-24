# Manual de custos do estudo de planta

## Princípios
- **Nada embutido.** Preços, tarifas, salários, encargos, câmbio e percentuais vêm do usuário (ou
  de um perfil regional), cada um com fonte e data-base.
- **Hierarquia de confiança do preço:** 1-cotacao · 2-preco-publico · 3-historico-indexado ·
  4-parametrico · 5-benchmark · 6-hipotese. Equipamento usado exige justificativa.
- **Sem mistura de moedas.** Moeda diferente da do estudo é recusada: informe o câmbio.
- **Sem extrapolação silenciosa.** Modelo paramétrico fora da faixa é recusado.
- **Sem cotação automática a fornecedores.**

## Composição
| Bloco | Como é calculado | Onde |
|---|---|---|
| CAPEX de equipamentos | Σ quantidade × preço × (1 + fator de instalação) | aba 16 |
| CAPEX adicional | itens fixos, % dos equipamentos ou % do subtotal acumulado | aba 17 |
| Faixa do CAPEX | CAPEX total × (1 + limites informados, classe AACE) | aba 25 |
| OPEX de energia | preço único × kWh, ou tarifa com demanda e tributos por dentro | abas 14 e 22 |
| OPEX de pessoal | efetivo × (salário × meses × (1 + encargos) + benefícios × 12) | aba 23 |
| OPEX de insumos e manutenção | por t alimentada, fixo, ou % do CAPEX de equipamentos | aba 24 |
| Memória de cálculo | como cada grandeza foi obtida | aba 35 |

Itens sem preço aparecem como "necessitam cotação" e entram com custo zero: **o CAPEX fica
subestimado** até serem preenchidos. A manutenção por fração do CAPEX herda essa subestimação.

## Instalação sem contar duas vezes
Os fatores de CAPEX adicional do perfil parcial ES/Brasil já incluem instalação mecânica (0,30).
Não informe também `installation_factor`.

## Atualizar custos com IA (aba 39)
A aba traz o Prompt Master para outra IA atualizar preços, com as colunas autorizadas e o
dicionário de dados. A IA externa não é invocada pelo CoreMiner; confira as fontes que ela citar.

## Dados hoje no repositório
Só os fatores de CAPEX do benchmark Iron Hills 2012 e a incerteza AACE classe 5 (fornecidos pelo
usuário, não verificados nas fontes originais). Veja `FONTES.md` e `dados/`.
