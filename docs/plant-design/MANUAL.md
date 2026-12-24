# Manual do estudo de planta (conceitual)

Estimativa de engenharia conceitual; não é orçamento nem cotação. O CoreMiner-Sim **não embute
preços, tarifas, câmbio, salários nem percentuais**: tudo vem do usuário, com fonte, data-base e
nível de preço (1 cotação · 2 preço público · 3 histórico indexado · 4 paramétrico · 5 benchmark ·
6 hipótese).

## Como usar
- API: `POST /api/plant/study` (JSON), `POST /api/plant/study/xlsx` (planilha), `GET /api/plant/prompt`
  (prompt da aba 39 para atualizar custos com uma IA externa).
- Aba web "Plant Economics": campos de vazão, horas, eficiência, moeda, tarifa de energia (todos os 8 campos ou nenhum) e JSON para o restante (perfil, pessoal, OPEX etc.).
- Comparar variantes: `POST /api/plant/compare` (ou `compare_variants`): base + lista de variantes com `overrides` (chave inteira substitui) e métrica `kwh_per_t`, `opex_per_t` ou `capex_total`. O ranking vale só para os valores informados.
- Em Python: `run_plant_study(PlantStudyRequest(...))` e `build_xlsx(study)`.
- Exemplos prontos em `coreminer.plant.demo`: `didactic_request()` (500 t/h, minério de ferro),
  `grinding_request()` (moagem + ciclone) e `pelletizing_request()` (sem potência publicada).

## Entradas do `PlantStudyRequest`
| Campo | O que é |
|---|---|
| `project`, `criteria`, `drive_efficiency`, `currency` | circuito simulado, critérios (vazão, horas, fatores), eficiência do acionamento, moeda |
| `bond_wi_kwh_t` | Wi de Bond por tag de cominuição: dá potência e ficha onde o modelo não publica |
| `prices`, `installation_factor` | preço por equipamento (com nível, fonte, data) e fator de instalação |
| `electricity_price_per_kwh` **ou** `tariff` | preço único, ou tarifa com ponta, demanda e tributos por dentro |
| `personnel` | cargos: postos, pessoas por posto (cobertura), salário, meses, encargos, benefícios |
| `opex_items` | reagentes, consumíveis, manutenção, água, outros: por t, fixo ou fração do CAPEX |
| `capex_adders` | civil, elétrica, indiretos, contingência: fixo, fração dos equipamentos ou do subtotal |
| `capex_uncertainty` | classe AACE e limites inferior/superior informados por você |
| `benchmark_model` + `benchmark_index` | benchmark paramétrico de Camm (1991), em USD de 1989 se índice = 911,9 |

Moedas diferentes entre itens e estudo são recusadas: informe o câmbio.

## Abas da planilha (só as que têm dados aparecem)
00 Capa · 03 Critérios · 10 Dimensionamento · 13 Consumo energético · 14 Tarifas · 16 CAPEX
equipamentos · 17 CAPEX adicionais · 21 Benchmark · 22 OPEX energia · 23 OPEX pessoal · 24 OPEX
insumos e manutenção · 25 Incerteza CAPEX · 34 Premissas · 35 Memória de cálculo · 38 Histórico ·
39 Atualizar custos com IA.

## Limites conhecidos
- Fórmulas da planilha conferidas por leitura e por conta equivalente em Python; **não** foram
  recalculadas em motor de planilha.
- Sem preços de equipamento: o CAPEX sai zerado e os itens aparecem como "necessitam cotação".
- Faixas de precisão por classe AACE não são embutidas (norma não citável aqui).
- Não há catálogo de normas, perfil regional pré-carregado nem otimização técnico-econômica; a aba
  "Plant Economics" da interface cobre vazão, horas, eficiência, moeda e um campo JSON para os demais campos (preços, tarifa, pessoal, OPEX, CAPEX adicional, incerteza).
- Referências completas de Bond e Plitt ainda a completar (ver `FONTES.md`).

## Perfil regional
Um perfil é um arquivo JSON (`plant/profile.py`, `RegionalProfile`) com `name`, `location`,
`currency`, `defaults` (tarifa, preço de energia, preços, pessoal, OPEX, CAPEX adicional,
incerteza, fator de instalação, eficiência) e `pending` (o que ainda falta). Uso:
`apply_profile(load_profile(caminho), corpo)` devolve o corpo da requisição com os padrões do perfil.

- Cada chave informada na requisição, mesmo vazia (`[]`), substitui a do perfil por inteiro.
  Um dump completo de `PlantStudyRequest` traz chaves vazias: remova as que devem vir do perfil.
- Tarifa e preço único de energia são excludentes: informar um deles descarta os dois do perfil.
- Moeda diferente da do perfil é recusada (informe o câmbio).
- `installation_in_adders: true` recusa `installation_factor > 0` (evita contar a instalação duas vezes).
- Perfil dentro da requisição: `{"profile": {...}}` (API ou campo JSON da aba) aplica os padrões e lista as pendências nas notas.
- Perfil incluído: `dados/perfil_es_brasil_parcial.json` (só fatores de CAPEX do benchmark Iron
  Hills 2012 e incerteza AACE classe 5; sem tarifa, salários nem preços locais; lista o que falta).
