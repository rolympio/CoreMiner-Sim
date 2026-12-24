# Manual científico do estudo de planta

O que o código calcula, com as equações implementadas. Estimativa conceitual; nada aqui substitui
ensaio, catálogo de fabricante ou engenharia detalhada. Referências ainda não verificadas por mim
nas publicações originais estão marcadas.

## 1. Critérios de projeto (`criteria.py`)
- Horas efetivas: informadas, **ou** programadas × disponibilidade × utilização (nunca as duas).
- Alimentação anual = vazão nominal × horas efetivas.
- Fator de projeto (1 a 2) afeta só a capacidade de projeto, nunca a produção nem a energia.

## 2. Balanço de dois produtos (`balance.py`)
Alimentação F (t/h) com teor f, concentrado de teor c, recuperação metalúrgica R:
concentrado = F·R·f/c; rejeito = F − concentrado; recuperação mássica = concentrado/F.
Caso didático do prompt: F = 500, f = 45 %, c = 65 %, R = 85 % → 294,23 t/h; 58,85 %.

## 3. Energia (`energy.py`)
- Potência elétrica = potência absorvida ÷ eficiência do acionamento (hipótese do usuário).
- Energia anual = potência elétrica × horas efetivas; equipamento reserva fica fora.
- Demanda simultânea = soma das potências elétricas dos equipamentos em operação.
- Cominuição pela lei de Bond: W = 10·Wi·(1/√P80 − 1/√F80) kWh/t (tamanhos em µm); potência = W ×
  vazão. Sem correções de eficiência (Rowland). Referência informada pelo usuário: Bond, F. C.,
  Trans. AIME, v. 193, p. 484-494, 1952.
- Hidrociclones: correlações de Plitt como implementadas em `coreminer.design.cyclone`.
  Referência informada pelo usuário: Plitt, L. R., CIM Bulletin, v. 69, n. 776, p. 114-123, 1976.

## 4. Fichas de equipamento (`datasheet.py`)
Moinho, britador (Bond) e bateria de ciclones (Plitt) têm potência e capacidade calculadas.
Os demais equipamentos têm ficha de processo: só vazão simulada × fator de projeto, sem
diâmetro, área, número de unidades nem modelo comercial (todos `needs_vendor_confirmation`).

## 5. Benchmark paramétrico (`parametric.py`)
Camm (1991), USBM IC 9298: Y = A·X^B, X em toneladas curtas/dia, dólares de 1989, atualizado por
razão de índices (M&S 1989 = 911,9). Calibrado para o sudoeste dos EUA (metais básicos e ouro),
**não** para minério de ferro nem Brasil: ordem de grandeza. Fora da faixa do modelo, é recusado.

## 6. Tarifa e tributos (`tariff.py`)
Custo anual = [energia × (f·p_ponta + (1−f)·p_fora) + 12 × (demanda_ponta·tar + demanda_fora·tar)]
÷ (1 − tributos). Tributos por dentro. Sem demanda contratada, usa a demanda simultânea nos dois
postos.

## 7. Pessoal (`personnel.py`)
Efetivo = postos × pessoas por posto (cobertura de turnos, folgas e férias).
Custo anual = efetivo × [salário × meses pagos × (1 + encargos) + benefícios × 12].

## 8. CAPEX adicional e incerteza (`capex_adders.py`, `uncertainty.py`)
Itens em ordem: valor fixo, fração do CAPEX de equipamentos, ou fração do subtotal acumulado.
Faixa de incerteza = CAPEX × (1 + limite inferior) e × (1 + limite superior); os limites e a
classe AACE são do usuário, com fonte.

## 9. Comparação de variantes (`compare.py`)
Roda o estudo para cada variante e ordena por kWh/t, OPEX/t ou CAPEX. O ranking é relativo aos
valores informados.

## O que não está validado
- Nenhum resultado foi comparado com dados de planta.
- As fórmulas da planilha nunca foram recalculadas em motor de planilha.
