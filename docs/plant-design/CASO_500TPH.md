# Caso didático 500 t/h (minério de ferro): resultado do fluxo vertical

Gerado por `coreminer.plant.demo.didactic_request()` e testado em `tests/test_plant_demo.py`.
Circuito: o de minério de ferro do CoreMiner (peneira, britador, moinho, espiral, flotação, filtro), com a alimentação escalada de 300 para 500 t/h **sem recalibrar**. Estimativa conceitual, sem validação industrial.

| Item | Resultado | Observação |
|---|---|---|
| Alimentação anual | 3.500.000 t | 500 t/h × 7.000 h (confere com o prompt) |
| Concentrado (filtro, underflow) | ≈ 264,9 t/h a 67,5% Fe, recuperação de Fe 85,3% | confere com o balanço de dois produtos independente (±1%) |
| Energia (só britador + moinho) | 52,9 GWh/ano, 15,1 kWh/t, demanda 7.560 kW | Bond com Wi **hipotético** (britador 12, moinho 14 kWh/t, origem D) |
| Benchmark Camm (flotação, 1 produto) | ≈ US$ 52,0 mi e US$ 5,04/st, em dólares de 1989 | usina inteira; ordem de grandeza, não preço |
| CAPEX por equipamento | 0 | **nenhum preço**: britador e moinho listados como "precisam de cotação" |

## Diferenças em relação às metas didáticas do prompt
O circuito de exemplo tem alimentação a 41,94% Fe, não 45%, e produz concentrado a 67,5% Fe, não 65%. Por isso o concentrado simulado (≈ 264,9 t/h) difere de 294,23 t/h. As metas do prompt continuam verificadas à parte por `plant.balance.two_product_balance` (294,23 t/h; 58,85%).

## Lacunas conhecidas
- Energia subestimada: peneira, espiral, flotação, filtro, bombas e transporte não têm potência no modelo.
- Wi de Bond são hipóteses; precisam de ensaio.
- Sem preços de equipamento, civil, elétrica, indiretos, OPEX de pessoal, reagentes e desgaste.
- Sem regionalização (tarifa, salários, câmbio) para o Espírito Santo.
