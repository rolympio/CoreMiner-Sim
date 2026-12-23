# CoreMiner Plant Design & Economics — Fase 1: auditoria e GAP

Estimativa preliminar de engenharia; não validada com dados de planta.

## Estado verificado (2026-12-22)
- Branch de trabalho: `feature/plant-design-economics` (a partir de `main` @ a883fc6). Versão 0.4.1. Licença: AGPL-3.0 (não alterar).
- Equipamentos em `src/coreminer/equipments/`: basic, capacity, classification, comminution, custom, cyclones, dewatering, flotation_magnetic, gravity_models, grinding, iron_ore, pelletizing, plant, separation.
- Já existe: módulo `design/` (CCDS: topologia, busca, otimização, diagnóstico), energia de Bond (`design/energy.py`, `comminution._bond_crusher_power_kw`), `mill_power_kw`/`size_mill`, exportação XLSX de resultados (`spreadsheet.to_xlsx`), importação Excel/CSV, interface React (DesignStudio, ConcentrationStudio), CI (`ci.yml`).
- Não existe: CAPEX, OPEX, biblioteca de custos, regionalização, tarifas, fichas de equipamento, memória de cálculo, classes AACE, exportação de estudo de engenharia. `KNOWN_LIMITATIONS.md` item 8 confirma a ausência de modelos econômicos.
- Meta didática do prompt conferida por cálculo direto: concentrado 294,23 t/h; rejeito 205,77 t/h; 2.059.615 t/ano; recuperação mássica 58,85 %. Bate com o texto.

## Matriz GAP
| Existente | Necessário | Lacuna | Prior. | Dependências | Critério de aceite |
|---|---|---|---|---|---|
| Entrada do circuito (Project) | Critérios de projeto (nominal, disponibilidade, utilização, fatores) | Modelo de dados e regra anti-dupla-contagem | Alta | — | Testes: nominal ≠ efetiva ≠ instalada; fatores aplicados uma vez |
| Pós-solver por unidade | Ficha de equipamento (tag, capacidade, qtd, potência, fonte) | Camada de dimensionamento fora do solver | Alta | Critérios | Ficha para cada unidade do exemplo, com fonte e limite |
| Bond no britador e no moinho | Motor de energia (motor, fator de carga, kWh/t, demanda) | Só energia de Bond; sem tarifa, demanda, motores | Alta | Fichas | kWh/t conferido por cálculo manual independente |
| — | Cost Library versionada (fonte, data-base, licença) | Inexistente; nenhum preço público levantado | Alta | Pesquisa de fontes | Registros só com fonte verificável; vazio ao invés de inventado |
| — | Custos paramétricos (expoente, índice, câmbio) | Inexistente; expoentes por família a pesquisar | Alta | Cost Library | Expoente por família com referência; extrapolação sinalizada |
| — | CAPEX (WBS, 3 métodos) | Inexistente | Alta | Custos, fichas | Soma da WBS fecha; fatores sem dupla contagem |
| — | OPEX (energia, reagentes, desgaste, pessoal) | Inexistente | Alta | Energia, perfil local | OPEX/t por categoria; fixo/variável separados |
| — | Perfil regional (ES, Brasil) | Inexistente; SINAPI/SICRO só para civil | Média | Pesquisa de fontes | Preço local substituível com recálculo |
| design/optimize (técnico) | Pareto técnico-econômico | Sem objetivos de custo | Média | CAPEX/OPEX | Pareto reproduzível, restrições físicas |
| — | Classe AACE, incerteza, Monte Carlo | Inexistente | Média | CAPEX | Classe por maturidade de entregáveis; sem P10/P50 sem modelo |
| to_xlsx (resultados) | XLSX de estudo com fórmulas vivas | Só valores; sem fórmulas, abas de custo | Alta | Tudo acima | Abre, recalcula com preço alterado, bate com o software |
| Web (Design/ConcentrationStudio) | Etapas do estudo, fichas, painéis | Sem telas de custo | Média | API | Fluxo de 10 etapas |

## Decisões que preciso do mantenedor (não são de código)
1. **Fontes de preço.** Não existe nenhum dado de custo no repositório, e eu não invento. Para a Fase 5 há duas rotas: (a) você fornece cotações/planilhas, (b) eu levanto só fontes públicas com licença (USGS, relatórios NI 43-101 públicos). Sem uma delas, a Cost Library sai com estrutura e sem valores.
2. **Escopo desta primeira entrega.** Sugiro fatiar: Fase 2 (critérios + modelos de dados) → Fase 3-4 (fichas e energia) com o caso didático de 500 t/h. CAPEX/OPEX só depois de definida a rota de fontes.
3. **Commit.** A branch existe localmente; este arquivo não foi commitado.
