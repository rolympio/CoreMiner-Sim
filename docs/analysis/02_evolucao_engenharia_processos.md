# Evolução em Engenharia de Processos — CoreMiner Sim

Data: 11/12/2026. Base: [diagnóstico técnico](01_diagnostico_tecnico.md).

Este documento avalia o que precisa ser evoluído para que o **CoreMiner Sim** deixe de ser um motor demonstrativo de balanço de massa e se torne uma ferramenta confiável tanto em **estudos de laboratório / planta piloto e auditorias de circuito** quanto na **tomada de decisão operacional e de investimento (OPEX/CAPEX) em usinas de beneficiamento e pelotização de minério de ferro**.

---

## 1. Fidelidade ao processo mineral e calibração com dados reais

### 1.1 Cominuição preditiva (moagem, remoagem, britagem e HPGR)

| Módulo | Lacuna atual | O que implementar para utilidade industrial |
|---|---|---|
| **Moinho de bolas (PBM)** | `residence_h` fixo (insensível à vazão/carga circulante), sem potência, cinética única para todos os minerais | 1) Acoplar $\tau = V_{\text{hold-up}} / Q_{\text{polpa}}$ ou escalar taxa $S$ pela potência específica (Herbst–Fuerstenau: $S_i = S_i^E \cdot (P / H)$). 2) Previsão de potência no eixo (Bond com fatores de Rowland EF1–EF8 e/ou Morrell C-Model). 3) Funções $S_i$ e $B_{ij}$ parametrizadas (Austin: $a_T, \alpha, \mu, \Lambda$ e $\phi, \gamma, \beta$) em vez de exigir preenchimento manual de matriz $n \times n$, com opção de cinética por espécie mineral (quartzo mais duro que hematita). |
| **Remoagem fina / Moinho vertical (Vertimill, IsaMill, SMD)** | Bond puro sem correção para finos e sem superfície específica | Incorporar fator de finos de Rowland (EF5 para $P_{80} < 75\text{ µm}$) e modo **Signature Plot** ($E_{sp} = a \cdot P_{80}^{-b}$ ou curva de ensaio de jarro/Levin) + estimativa de **superfície específica Blaine (cm²/g)** a partir da distribuição granulométrica e densidade, essencial para especificação de *pellet feed* (ex.: 1.800–2.200 cm²/g). |
| **HPGR** | Energia específica não altera a granulometria | Acoplar a energia específica ($E_{sp}$, kWh/t) e pressão operacional à quebra (modelo Torres & Casali ou Morrell–Tondo–Shi / compressão de leito $t_{10} = A(1 - e^{-b E_{cs}})$), mantendo separação centro/bordas e alerta de capacidade/velocidade periférica. |
| **Britador (Whiten)** | $K_1, K_2$ desconectados de CSS, vazão e potência | Vincular $K_1, K_2$ à abertura fechada (CSS), tipo de britador (mandíbula, cônico, giratório) e fator de carga; adicionar previsão de potência (Whiten/Bond) e aviso de sobrecarga de capacidade. |
| **Equipamentos ausentes** | Sem SAG/AG, moinho de barras e britador terciário/quaternário calibrável | Introduzir modelo simplificado de moinho SAG/AG (JKSimMet/Morrell ou energia específica) e moinho de barras para fechar fluxogramas completos de usinas de itabirito e hematita. |

### 1.2 Classificação, efeito de densidade e limites hidráulicos

1. **Correção imediata de $\rho_s$ no Plitt (`B1`):** substituir a média aritmética por `Stream.solids_density_t_m3` e expor $d_{50}$ efetivo (não corrigido), $R_v$, `% sólidos` em massa e volume no underflow e razão de carga circulante.
2. **Classificação dependente de densidade:** em hidrociclones de minério de ferro, a hematita ($\rho \approx 5,1\text{–}5,26\text{ t/m³}$) sofre corte em tamanho significativamente menor que o quartzo ($\rho \approx 2,65\text{ t/m³}$), segundo $d_{50c,k} \propto (\rho_k - \rho_{\text{polpa}})^{-0,5}$. Modelar $d_{50c}$ por espécie reproduz o acúmulo de ferro no underflow (sobremoagem preferencial) e evita erros grosseiros na previsão de distribuição de Fe por faixa granulométrica.
3. **Limites operacionais e alertas físicos no ciclone:** emitir avisos automáticos para risco de *roping* ($C_v^{\text{UF}} > 50\text{–}55\%$ ou razão $D_u/D_o$ fora da faixa), pressão fora de $30\text{–}250\text{ kPa}$, ou $C_v$ de alimentação acima de $40\%$; adicionar modelo opcional de **Nageswararao** (mais usado que Plitt em circuitos industriais modernos de minério de ferro) e correção de viscosidade/efeito *fish-hook*.
4. **Peneiramento por capacidade e área:** evoluir `VibratingScreen` para modelo Karra/Whiten (área útil da tela, espessura de leito na descarga, fator de umidade/tela úmida vs seca e desvio real de finos para o oversize).

### 1.3 Liberação mineral e concentração preditiva

O maior salto de fidelidade física para usinas de minério de ferro está na etapa de concentração:

1. **Dependência granulométrica na concentração (curto/médio prazo):**
   - **Flotação reversa catiônica de minério de ferro:** modelar $k(d)$ por faixa granulométrica (queda acentuada para quartzo grosso $> 150\text{–}212\text{ µm}$ e perda de seletividade em lamas $< 10\text{–}15\text{ µm}$), arraste mecânico dependente do tamanho ($ENT(d)$ tipo Savassi/Kirjavainen), balanço **célula a célula** (atualizando vazão volumétrica e $\tau_k$ a cada célula do banco) e efeito de reagentes (dosagem de coletor amina, depressor amido, pH). Emitir alerta quando $P_{80}$ de alimentação estiver fora da janela típica de flotação ($< 150\text{ µm}$).
   - **Separação magnética (WHIMS / LIMS):** substituir o divisor declarado por curva de captura dependente do campo magnético (Gauss / Tesla), susceptibilidade magnética da espécie, tamanho de partícula (arraste de finos não magnéticos na matriz) e vazão específica por matriz.
   - **Separação gravítica (espirais / jigues):** incluir dependência de $E_p(d)$ e $\rho_{50}(d)$ com o tamanho de partícula (perda de eficiência em finos $< 75\text{ µm}$ e grossos $> 1\text{ mm}$) e capacidade hidráulica por calha/início de espiral.
2. **Representação de liberação mineral (médio/longo prazo):**
   - Evoluir o conceito de espécies puras para suportar **classes de liberação / partículas mistas (*middlings*)** (ex.: frações 0%, 25%, 50%, 75%, 100% de hematita em quartzo) com matriz de liberação na cominuição (modelo Wiegel ou King/Gay). Sem partículas mistas, qualquer separador ideal consegue 69,9% Fe com 100% de recuperação, superestimando o teto metalúrgico real de itabiritos compactos.

### 1.4 Pelotamento a frio e integração com queima (`PotGrateSimulator`)

1. **Disco/tambor de pelotamento realista:** sair da distribuição Rosin–Rammler declarada para um modelo semi-empírico de crescimento/coalescência sensível à umidade da alimentação (janela crítica ~8,5–10,5%), superfície específica (Blaine), dosagem de aglomerante (bentonita/polímero orgânico), tempo de residência e taxa de carga circulante da peneira de rolos, além de reportar **densidade aparente e porosidade estimada da pelota verde** (corrigindo a limitação atual documentada em `ARCHITECTURE.md` linha 138).
2. **Ponte direta `CoreMiner-Sim → PotGrateSimulator`:** em vez de reimplementar toda a termoquímica de forno de grelha móvel do zero dentro do `CoreMiner-Sim` (onde `Stream` hoje não tem gás nem temperatura), definir um **contrato de exportação/acoplamento** que transfere diretamente do circuito de beneficiamento + pelotamento para o `PotGrateSimulator`:
   - distribuição granulométrica das pelotas verdes (`peneira.product`),
   - umidade em base úmida,
   - composição química completa (Fe, SiO₂, Al₂O₃, CaO, MgO, PPC, teor de magnetita/hematita e carbono/fundente dosados no misturador de pelotamento).
   Isso conecta a cadeia completa **ROM → Beneficiamento → Pelotamento → Queima (Pot Grate / Grelha Móvel)** entre os dois aplicativos do mesmo ecossistema.

### 1.5 Reconciliação de balanço e calibração com campanhas reais

Hoje `calibration.py` assume que os dados de amostragem "já chegam reconciliados" e só calibra um único `PlittCyclone` em um único ponto. Em usinas reais, dados de amostragem sempre têm erro experimental e nunca fecham o balanço bruto.

1. **Módulo de reconciliação de dados de amostragem:** ajustar vazões, granulometrias e teores medidos (alimentação, produtos e correntes internas) via mínimos quadrados ponderados por desvio-padrão de amostragem (método de Lagrange / estilo BILMAT), gerando relatório de desvios e detecção de erros grosseiros (*outliers*).
2. **Calibração multi-campanha e multi-equipamento:**
   - Habilitar calibração direta para **`CycloneBattery`** (dividindo por `units_in_parallel`), incluindo passante do **overflow + underflow**, ajuste de **F4 com pressão medida** e otimização em circuito fechado.
   - Estender calibração para **PBM (`BallMill`)**, **Britador (`Whiten`)**, **HPGR**, **Vertimill** e **Flotação (`k`, `entrainment`)** a partir de múltiplas campanhas operacionais simultâneas.
   - **Análise de identificabilidade e incerteza:** calcular a matriz Jacobiana e a covariância dos parâmetros ajustados (`JᵀJ`), emitindo alertas objetivos quando parâmetros forem colineares/não identificáveis (fechando P-002) e reportando intervalos de confiança.
   - **Separação treino × validação:** permitir reservar uma campanha cega de planta para exibir erro fora da amostra (*hold-out*), evitando sobreajuste.

---

## 2. Otimização operacional

Para apoiar engenheiros de operação no dia a dia de usina, o simulador precisa responder perguntas do tipo *"qual ajuste de planta maximiza a recuperação metálica ou a produção respeitando SiO₂ ≤ 1,5% e pressão do ciclone ≤ 140 kPa?"*:

1. **Variáveis manipuláveis de rotina:**
   - **Circuito de moagem/classificação:** água de diluição na caixa de bomba (controla `% sólidos` no overflow e carga circulante), número de ciclones abertos na bateria, diâmetros de ápex/vortex, potência/taxa de alimentação nova.
   - **Circuito de concentração:** número de linhas/células em operação, tempo de residência, vazão de água de lavagem, recuperação de água na espuma (flotação reversa), intensidade de campo (WHIMS).
   - **Desaguamento e pelotamento:** `% sólidos` do underflow do espessador, umidade da torta de filtragem (impacto direto no disco de pelotamento), dosagem de aglomerante e aberturas de corte da peneira de rolos.
2. **Análise de sensibilidade 1D/2D (varredura paramétrica):** variar automaticamente 1 ou 2 parâmetros em faixa definida (ex.: água na caixa de bomba de 150 a 350 m³/h × abertura do ápex de 4 a 7 cm) e plotar a resposta de KPIs (P80, carga circulante, pressão, Fe%, SiO₂%, recuperação metálica).
3. **Otimização restrita automática:** otimizador numérico (SciPy `minimize` / `differential_evolution` / SLSQP) sobre o fluxograma com função-objetivo configurável (maximizar recuperação de Fe, maximizar t/h de concentrado ou minimizar kWh/t) sujeito a **restrições duras** (ex.: `SiO₂ <= 1,5%`, `P80 <= 45 µm`, `pressão <= 150 kPa`, `utilização HPGR <= 95%`, `Cv_UF <= 50%`).

---

## 3. Eficiência energética, água e custos operacionais (OPEX)

Atualmente apenas `Hpgr` e `VerticalMill` exibem potência/energia específica; `BallMill`, `Crusher`, bombeamento de polpa, flotação, separadores magnéticos e filtragem têm **consumo energético zero** no simulador.

### 3.1 Balanço energético específico (kWh/t)
- **Cominuição:** integrar potência calculada (kW) em britadores, HPGR, moinhos de bolas e moinhos verticais, consolidando **kWh/t alimentado (ROM)** e **kWh/t de concentrado final** (que reflete a recuperação mássica!).
- **Bombeamento de polpa:** adicionar bloco/modelo de **Bomba de polpa** (altura manométrica estática + perda de carga + pressão requerida pelo ciclone / rendimento da bomba) para contabilizar energia elétrica de recirculação — crucial ao avaliar trade-offs de carga circulante e diluição.
- **Concentração e desaguamento:** fatores específicos configuráveis (kWh/m³ de polpa ou kWh/t) para agitação/sopradores de flotação, bobinas WHIMS, espessadores e bombas de vácuo/prensas de filtragem.

### 3.2 Balanço hídrico
- Distinguir **água nova (make-up)** de **água recirculada** (overflow de espessadores, filtrado de filtros, retorno de barragem/pilha).
- Reportar KPIs ambientais e operacionais: **m³ de água nova por tonelada de concentrado**, percentual de recirculação de água e umidade dos rejeitos enviados à disposição.

### 3.3 Modelo de OPEX e simulação de insumos
- Associar custos unitários configuráveis por projeto:
  - Energia elétrica (BRL/MWh ou USD/MWh),
  - Meios moedores e revestimentos (kg/t ou g/kWh × preço unitário, com correlação por índice de abrasão $A_i$ de Bond),
  - Reagentes e insumos (amina, amido, NaOH, floculante, bentonita em g/t ou kg/t),
  - Água nova e custo de disposição de rejeitos (barragem vs filtragem/*dry stacking*).
- Permitir comparar cenários diretamente pelo **OPEX específico (USD/t de concentrado dentro da especificação)** e **margem líquida** (receita ajustada por prêmio/penalidade de Fe e SiO₂ menos OPEX).

---

## 4. Qualidade do produto e apoio a decisões de CAPEX

### 4.1 Química completa e especificações comerciais
Hoje `SpeciesSpec` aceita apenas `fe_percent` e `sio2_percent`. Em minério de ferro e pelotização, decisões de rota e blend dependem de:
- **Elementos obrigatórios:** `Fe`, `SiO₂`, `Al₂O₃`, `P`, `Mn`, `PPC (LOI)`, `CaO`, `MgO`, `TiO₂` (dicionário extensível `assays: dict[str, float]` por espécie, mantendo compatibilidade com `fe_percent` e `sio2_percent`).
- **Índices derivados:** razão `SiO₂/Al₂O₃`, basicidade binária (`CaO/SiO₂`) e quaternária (`(CaO+MgO)/(SiO₂+Al₂O₃)`), recuperação mássica global, recuperação metálica por elemento e **especificação alvo** (ex.: *Sinter Feed*, *Pellet Feed BF*, *Pellet Feed DR* com `SiO₂ + Al₂O₃ < 2,0%`) com indicação visual de conformidade (dentro/fora de spec).
- **Indicadores físicos de *pellet feed*:** `%-45 µm` (`%-325#`), `P80`, superfície específica Blaine estimada e umidade da torta.

### 4.2 Análises *what-if* e embasamento de CAPEX
Com cenários persistentes no arquivo de projeto, modelos de energia/OPEX e restrições de capacidade, o engenheiro passa a embasar estudos conceituais (FEL1/FEL2) e de *debottlenecking*:
- **Substituição tecnológica:** comparar circuito convencional (britagem terciária + moinho de bolas) vs **HPGR + Vertimill** em kWh/t, consumo de bolas e CAPEX incremental.
- **Recuperação de rejeitos / ampliação de recuperação metálica:** avaliar adição de estágio *scavenger/cleaner* de flotação ou estágio **WHIMS** nos rejeitos de espiral/flotação (ganho de +2–4% em recuperação de Fe vs investimento e OPEX).
- **Desaguamento e sustentabilidade:** simular impacto de filtro-prensa para rejeitos no balanço de água nova da planta.
- **Análise econômica incremental:** calculadora de **VPL, TIR e Payback** comparando um cenário "Base" contra um cenário "Projeto" (delta de produção de concentrado + delta de OPEX vs CAPEX informado pelo engenheiro).

---

## 5. UX para engenheiros de processo

A interface atual é limpa e rápida, mas exige muito trabalho manual para interpretar o comportamento de uma usina. Melhorias prioritárias de experiência:

1. **Fluxograma informativo (anotações ao vivo no canvas):**
   - Exibir etiquetas configuráveis sobre as arestas (correntes) após a simulação: vazão de sólidos (`t/h`), `% sólidos`, `P80`, `Fe%`, `SiO₂%`.
   - Exibir selos de status nos blocos: utilização de capacidade (`%`), alertas em amarelo (ex.: equipamento inerte, risco de *roping*, fora de faixa), e destaque visual da carga circulante nos laços de reciclo.
2. **Gráficos essenciais de engenharia mineral:**
   - **PSD interativo com seletor de correntes:** permitir ligar/desligar **qualquer corrente interna** no `PsdChart` (não apenas alimentações e produtos), com opção de escala Rosin–Rammler / Gates–Gaudin–Schuhmann e linha de referência em `45 µm` / `P80`.
   - **Curva de partição / Tromp:** gráfico automático para ciclones, peneiras e separadores gravíticos (eficiência real e corrigida vs tamanho/densidade, destacando $d_{50c}$, $d_{50}$ efetivo e *bypass* de finos $R_w$).
   - **Curva Teor × Recuperação:** plotar `Fe (%)` e `SiO₂ (%)` vs `Recuperação de Fe (%)` ao comparar cenários ou varreduras paramétricas, com faixas de especificação comercial.
   - **Diagrama de Sankey:** fluxos proporcionais de **massa de sólidos**, **massa de Fe contido**, **água** e **energia elétrica (kW)** pela planta.
   - **Histórico de convergência:** gráfico logarítmico do resíduo do Wegstein por iteração (os dados `residual_history` já vêm da API, mas hoje não são exibidos!).
3. **Gestão robusta de malha, espécies e cenários:**
   - **Migração automática ao editar malha/espécies:** ao adicionar/remover uma peneira ou espécie mineral, reinterpolar/ajustar alimentações e parâmetros com confirmação clara em vez de quebrar a simulação (`B5`).
   - **Persistência de cenários no `.json`:** salvar cenários nomeados (com parâmetros, indicadores e resultados) dentro do arquivo de projeto para permitir comparação entre sessões e compartilhamento em equipe.
   - **Tabela comparativa lado a lado (delta entre cenários):** mostrar diferenças absolutas e percentuais ($\Delta$ t/h, $\Delta$ Fe%, $\Delta$ RecFe%, $\Delta$ kWh/t, $\Delta$ OPEX).
4. **Exportação de relatórios de engenharia:**
   - **Excel completo (`.xlsx`):** incluir abas adicionais para `Resumo e KPIs`, `Indicadores por Equipamento`, `Parâmetros e Versões` (incluindo SHA-256 de modelos do usuário e status de calibração), `Avisos e Balanço` (resíduos por equipamento) e `Comparação de Cenários`.
   - **Relatório executivo (HTML/PDF):** gerar memorial de cálculo imprimível com imagem do fluxograma, tabela de balanço de massa/químico, gráficos PSD/partição, avisos de validade e metadados de rastreabilidade.
