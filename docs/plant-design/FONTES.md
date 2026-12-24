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

## Dados fornecidos pelo usuário (levantamento por outra IA, 2026-12-24)
Status: **não verificados por mim**; não consegui abrir as fontes. Usar como referência de nível 5
(benchmark) até serem conferidos nos documentos originais.

- `dados/capex_fatores_iron_hills_2012.json`: fatores de CAPEX adicional (BBA, Iron Hills Scoping
  Study, NI 43-101, 2012, Tabela 21-2, p. 176), normalizados sobre o custo dos equipamentos:
  diretos 1,48 + indiretos 0,62 + contingência 0,62, total 3,72 × equipamentos. Projeto canadense de
  2012: ordem de grandeza, não orçamento para o Espírito Santo. Exclui infraestrutura externa.
  A instalação mecânica (0,30) já está nos adicionais: **não** informar `installation_factor`.
- Incerteza AACE classe 5: −50 % a +100 %, limites externos típicos (AACE 47R-11, Tabela 1).
- Referências: Bond (1952, Trans. AIME 193, p. 484-494) e Plitt (1976, CIM Bulletin 69(776),
  p. 114-123), sem DOI localizado.
- **Tarifa A4 incompleta**: só a fração de ponta (0,0856, cálculo para carga constante em 2026)
  foi levantada; faltam as tarifas de energia e demanda da RH ANEEL 3.600, então nenhuma `tariff`
  foi montada. ICMS/PIS/COFINS têm bases e alíquotas efetivas por verificar.
- Preços de equipamentos (USA 2020 e Brasil 2026, nível 5) e salários regionais (medianas de
  CAGED por ocupação, sem recorte setorial) **não foram cadastrados**: não são do porte da planta
  nem do setor, e preço sem tag do circuito não entra no estudo.
- Pendências: PTAX de 24/12/2026, CEPCI atual, salários por cargo, CCT, escala de turnos,
  preços industriais de insumos, manutenção como fração do CAPEX.
