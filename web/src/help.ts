/** Nome curto, explicação e (quando ajuda) unidade de cada parâmetro. */
export type Help = { label: string; help: string; unit?: string };

const FRACTION = 'fração de 0 a 1';

export const HELP: Record<string, Help> = {
  // Fluxo
  n_inputs: {
    label: 'Número de entradas',
    help: 'Quantas correntes este bloco junta (2 a 6).',
    unit: 'unidades',
  },
  fraction_to_first: {
    label: 'Fração para a 1ª saída',
    help: 'Parte da corrente que vai para a saída "first". Ex.: 0,3 = 30%.',
    unit: FRACTION,
  },
  // Moinho de bolas
  selection_per_h: {
    label: 'Taxa de quebra (S)',
    help: 'Quão depressa cada faixa de tamanho se quebra. Maior = quebra mais. O fundo é sempre 0.',
    unit: '1/h',
  },
  breakage: {
    label: 'Para onde vão os fragmentos (B)',
    help: 'Cada coluna é o tamanho que quebrou; cada linha, o tamanho de destino. Cada coluna deve somar 1.',
    unit: FRACTION,
  },
  residence_h: {
    label: 'Tempo dentro do moinho',
    help: 'Tempo médio que o material fica no moinho. Ex.: 0,25 h = 15 minutos.',
    unit: 'horas',
  },
  // Ciclones por curva
  d50c_um: {
    label: 'Tamanho de corte (d50c)',
    help: 'Tamanho que se divide meio a meio entre overflow e underflow.',
  },
  sharpness: {
    label: 'Nitidez do corte',
    help: 'Quanto maior, mais precisa a separação. Usual: 1,5 a 3 em ciclones; 4 a 10 em peneiras.',
    unit: 'sem unidade',
  },
  water_to_underflow: {
    label: 'Água para o underflow',
    help: 'Parte da água que sai pelo underflow, arrastando finos junto.',
    unit: FRACTION,
  },
  // Plitt
  cyclone_cm: { label: 'Diâmetro do ciclone (Dc)', help: 'Diâmetro interno da parte cilíndrica.' },
  inlet_cm: { label: 'Diâmetro da entrada (Di)', help: 'Bocal por onde a polpa entra.' },
  vortex_cm: {
    label: 'Vortex finder (Do)',
    help: 'Tubo central superior, por onde saem os finos.',
  },
  apex_cm: { label: 'Ápex (Du)', help: 'Abertura inferior, por onde saem os grossos.' },
  free_vortex_cm: {
    label: 'Altura livre (h)',
    help: 'Distância entre o fim do vortex finder e o ápex.',
  },
  d50_factor: {
    label: 'Ajuste do corte (F1)',
    help: '1 = correlação original. Altere só com dados de planta (ou use Calibrar).',
    unit: 'multiplicador',
  },
  split_factor: {
    label: 'Ajuste da divisão de polpa (F2)',
    help: '1 = correlação original.',
    unit: 'multiplicador',
  },
  sharpness_factor: {
    label: 'Ajuste da nitidez (F3)',
    help: '1 = correlação original.',
    unit: 'multiplicador',
  },
  pressure_factor: {
    label: 'Ajuste da pressão (F4)',
    help: 'Pressão medida dividida pela calculada. 1 = sem ajuste.',
    unit: 'multiplicador',
  },
  units_in_parallel: {
    label: 'Quantidade em paralelo',
    help: 'Número de equipamentos iguais dividindo a alimentação.',
    unit: 'unidades',
  },
  rated_solids_tph: {
    label: 'Capacidade de sólidos por unidade',
    help: 'Limite nominal de sólidos secos de um equipamento. Use 0 se desconhecido. Apenas para avaliar sobrecarga.',
    unit: 't/h',
  },
  rated_pulp_m3h: {
    label: 'Capacidade de polpa por unidade',
    help: 'Limite volumétrico de alimentação de um equipamento. Use 0 se desconhecido. Não altera a separação.',
    unit: 'm³/h',
  },
  // Separadores por recuperação
  recovery_to_concentrate: {
    label: 'Recuperação ao concentrado',
    help: 'Parte de cada mineral que vai para o concentrado.',
    unit: FRACTION,
  },
  water_to_concentrate: {
    label: 'Água para o concentrado',
    help: 'Parte da água que acompanha o concentrado.',
    unit: FRACTION,
  },
  // Britador e HPGR
  k1_um: {
    label: 'Menor tamanho britado (K1)',
    help: 'Partículas menores que isso passam sem quebrar. Relacionado à abertura do britador.',
  },
  k2_um: {
    label: 'Tamanho sempre britado (K2)',
    help: 'Partículas maiores que isso sempre quebram. Deve ser maior que K1.',
  },
  k3: {
    label: 'Forma da curva (K3)',
    help: 'Como a chance de britagem cresce entre K1 e K2. Usual: 2,3.',
    unit: 'sem unidade',
  },
  phi: {
    label: 'Parcela de finos na quebra (φ)',
    help: 'Peso do termo que gera finos na função de Austin.',
    unit: FRACTION,
  },
  gamma: {
    label: 'Expoente dos finos (γ)',
    help: 'Menor = mais finos. Usual: 0,5 a 1,5.',
    unit: 'sem unidade',
  },
  beta: {
    label: 'Expoente dos grossos (β)',
    help: 'Controla os fragmentos maiores. Usual: 2 a 5.',
    unit: 'sem unidade',
  },
  edge_fraction: {
    label: 'Material pelas bordas',
    help: 'Parte que passa nas laterais dos rolos, com pouca britagem.',
    unit: FRACTION,
  },
  edge_size_factor: {
    label: 'Bordas: quantas vezes mais grosso',
    help: 'Multiplica K1 e K2 na região das bordas.',
    unit: 'vezes',
  },
  roll_diameter_m: { label: 'Diâmetro dos rolos', help: 'Usado na vazão específica.' },
  roll_width_m: { label: 'Largura dos rolos', help: 'Comprimento útil do rolo.' },
  gap_mm: { label: 'Abertura entre os rolos', help: 'Abertura em operação, não a de parada.' },
  roll_speed_m_s: { label: 'Velocidade dos rolos', help: 'Velocidade na superfície do rolo.' },
  flake_density_t_m3: {
    label: 'Densidade da placa',
    help: 'Densidade do material compactado que sai (flake).',
  },
  specific_energy_kwh_t: {
    label: 'Energia específica',
    help: 'Energia gasta por tonelada. Calcula a potência; não muda a granulometria.',
  },
  // Peneira e gravítico
  d50_um: { label: 'Tamanho de corte', help: 'Tamanho com 50% de chance de ficar retido.' },
  water_to_oversize: {
    label: 'Água para o retido',
    help: 'Parte da água que sai com o material retido.',
    unit: FRACTION,
  },
  rho50_t_m3: {
    label: 'Densidade de corte',
    help: 'Mineral com essa densidade se divide meio a meio.',
  },
  ep_t_m3: {
    label: 'Imperfeição (Ep)',
    help: 'Quanto menor, mais precisa a separação. Espirais: cerca de 0,3 a 1.',
  },
  // Flotação
  cells: {
    label: 'Células em série',
    help: 'Número de células iguais, uma após a outra.',
    unit: 'unidades',
  },
  residence_min: {
    label: 'Tempo por célula',
    help: 'Usado somente quando o volume da célula é 0.',
    unit: 'minutos',
  },
  rate_per_min: {
    label: 'Velocidade de flotação (k)',
    help: 'Por mineral: maior = flota mais. Na flotação reversa, o quartzo tem k alto e a hematita, baixo.',
    unit: '1/min',
  },
  water_to_froth: {
    label: 'Água para a espuma',
    help: 'Parte da água que sai na espuma.',
    unit: FRACTION,
  },
  entrainment: {
    label: 'Arraste mecânico',
    help: 'Quanto de partícula sobe junto com a água sem aderir à bolha.',
    unit: FRACTION,
  },
  cell_volume_m3: {
    label: 'Volume de cada célula',
    help: 'Se maior que 0, o tempo é calculado pela vazão de polpa.',
  },
  gas_holdup: {
    label: 'Ar dentro da célula',
    help: 'Parte do volume ocupada por bolhas.',
    unit: FRACTION,
  },
  // Desaguamento
  solids_recovery: {
    label: 'Sólidos no adensado/torta',
    help: 'Parte dos sólidos que não se perde na água.',
    unit: FRACTION,
  },
  underflow_solids_percent: {
    label: '% de sólidos na saída',
    help: 'Espessador: cerca de 60 a 70%. Filtro (torta): cerca de 90%.',
    unit: '% em massa',
  },
  // Moinho vertical
  power_kw: { label: 'Potência no eixo', help: 'Potência líquida usada na moagem.' },
  work_index_kwh_t: {
    label: 'Índice de Bond (Wi)',
    help: 'Dureza do minério para moagem, obtida em ensaio.',
  },
  energy_factor: {
    label: 'Fator de energia',
    help: '1 = moinho de bolas. Moinho vertical costuma ficar perto de 0,65 a 0,85.',
    unit: 'multiplicador',
  },
  uniformity: {
    label: 'Uniformidade dos tamanhos (n)',
    help: 'Maior = tamanhos mais parecidos entre si.',
    unit: 'sem unidade',
  },
  // Pelotamento
  d63_um: {
    label: 'Tamanho característico da pelota',
    help: '63% da massa de pelotas é menor que este tamanho.',
  },
  lower_cut_um: { label: 'Corte inferior', help: 'Pelotas menores que isso retornam como finos.' },
  upper_cut_um: {
    label: 'Corte superior',
    help: 'Pelotas maiores que isso retornam como grossos.',
  },
  // Personalizado
  output_names: {
    label: 'Nomes das saídas',
    help: 'Um nome por linha (até 8). Cada nome cria uma porta.',
    unit: 'texto',
  },
  recovery: {
    label: 'Distribuição dos minerais',
    help: 'Parte de cada mineral em cada saída. Cada coluna deve somar 1.',
    unit: FRACTION,
  },
  water: {
    label: 'Distribuição da água',
    help: 'Parte da água em cada saída. A soma deve ser 1.',
    unit: FRACTION,
  },
  // Bomba de polpa
  target_solids_percent: {
    label: '% de sólidos alvo',
    help: 'Se maior que 0, estima a água de diluição necessária para atingir esse percentual.',
    unit: '% em massa',
  },
  head_m: {
    label: 'Altura manométrica (H)',
    help: 'Altura de coluna de polpa na entrada do ciclone ou altura total da bomba.',
    unit: 'm',
  },
  pump_efficiency: {
    label: 'Eficiência da bomba',
    help: 'Rendimento global bomba + motor usado na estimativa de potência.',
    unit: FRACTION,
  },
  // Peneiras e classificação (SCR2, KSCN, SCR1, CYCL, CYCA, ELUT)
  aperture_um: {
    label: 'Abertura da tela',
    help: 'Abertura nominal da malha da peneira.',
    unit: 'µm',
  },
  aperture_mm: {
    label: 'Abertura da tela',
    help: 'Abertura quadrada da tela da peneira.',
    unit: 'mm',
  },
  efficiency: {
    label: 'Eficiência de peneiramento',
    help: 'Fração dos finos abaixo da malha que efetivamente atravessam a tela.',
    unit: FRACTION,
  },
  oversize_moisture_pct: {
    label: 'Umidade no oversize',
    help: 'Água superficial retida na fração grossa.',
    unit: '%',
  },
  wire_diameter_mm: {
    label: 'Diâmetro do fio',
    help: 'Espessura do arame da tela usada no cálculo de área aberta (Karra).',
    unit: 'mm',
  },
  inclination_deg: {
    label: 'Inclinação da peneira (θ)',
    help: 'Ângulo do deck em relação à horizontal.',
    unit: '°',
  },
  screen_length_m: {
    label: 'Comprimento da tela (L)',
    help: 'Comprimento útil de peneiramento.',
    unit: 'm',
  },
  screen_width_m: {
    label: 'Largura da tela (W)',
    help: 'Largura útil de peneiramento.',
    unit: 'm',
  },
  bulk_density_kg_m3: {
    label: 'Densidade aparente',
    help: 'Massa específica aparente do minério solto sobre a peneira.',
    unit: 'kg/m³',
  },
  wet_screening: {
    label: 'Peneiramento úmido',
    help: 'Ativa o fator de lavagem E de Karra para peneiras com jatos de água.',
    unit: 'sim/não',
  },
  k0_per_s: {
    label: 'Constante congestionada (k0)',
    help: 'Taxa cinética de passagem na região congestionada da peneira (King).',
    unit: '1/s',
  },
  s0_per_s: {
    label: 'Constante separada (s0)',
    help: 'Taxa cinética de passagem na região livre/separada da peneira.',
    unit: '1/s',
  },
  sigma: {
    label: 'Expoente separado (σ)',
    help: 'Expoente da dependência com o tamanho na região separada.',
    unit: 'sem unidade',
  },
  transport_velocity_m_s: {
    label: 'Velocidade de transporte',
    help: 'Velocidade média de deslocamento do leito ao longo da tela.',
    unit: 'm/s',
  },
  adhesion_fraction: {
    label: 'Adesão de finos',
    help: 'Fração de finos que permanece aderida ao oversize.',
    unit: FRACTION,
  },
  water_to_undersize: {
    label: 'Água ao undersize',
    help: 'Fração da água que atravessa a tela úmida (Rogers).',
    unit: FRACTION,
  },
  efficiency_alpha: {
    label: 'Parâmetro α de Rogers',
    help: 'Controla a nitidez da curva de peneiramento úmido.',
    unit: 'sem unidade',
  },
  cyclone_m: {
    label: 'Diâmetro do ciclone (Dc)',
    help: 'Diâmetro interno da seção cilíndrica em metros.',
    unit: 'm',
  },
  h_over_dc: {
    label: 'Razão h/Dc',
    help: 'Altura livre de vórtice dividida pelo diâmetro do ciclone.',
    unit: 'sem unidade',
  },
  di_over_dc: {
    label: 'Razão Di/Dc',
    help: 'Diâmetro equivalente de entrada dividido por Dc.',
    unit: 'sem unidade',
  },
  do_over_dc: {
    label: 'Razão Do/Dc',
    help: 'Diâmetro do vortex finder dividido por Dc.',
    unit: 'sem unidade',
  },
  du_over_dc: {
    label: 'Razão Du/Dc',
    help: 'Diâmetro do ápex dividido por Dc.',
    unit: 'sem unidade',
  },
  viscosity_pa_s: {
    label: 'Viscosidade da polpa',
    help: 'Viscosidade efetiva da fase fluida (água = 0,001 Pa·s).',
    unit: 'Pa·s',
  },
  density_exponent: {
    label: 'Expoente de densidade (n)',
    help: 'Sensibilidade do tamanho de corte d50 à densidade de cada mineral (típico 0,5).',
    unit: 'sem unidade',
  },
  slurry_density_fraction: {
    label: 'Fração de densidade na zona',
    help: 'Peso da densidade aparente da polpa na zona de classificação do ciclone.',
    unit: FRACTION,
  },
  bypass_fraction: {
    label: 'Bypass de finos',
    help: 'Fração de curto-circuito de finos ao underflow ou concentrado.',
    unit: FRACTION,
  },
  sharpness_index: {
    label: 'Índice de nitidez (SI)',
    help: 'Razão d25/d75 (entre 0 e 1; quanto mais perto de 1, mais nítido o corte).',
    unit: FRACTION,
  },
  partition_model: {
    label: 'Função de partição',
    help: 'Forma matemática da curva: lynch, rosin_rammler ou logistic.',
    unit: 'texto',
  },
  cut_velocity_m_s: {
    label: 'Velocidade de corte (V50)',
    help: 'Velocidade ascensional da água que divide a sedimentação ao meio.',
    unit: 'm/s',
  },
  sphericity: {
    label: 'Esfericidade (ψ)',
    help: 'Fator de forma da partícula (1 = esfera perfeita; típico 0,7 a 0,9).',
    unit: FRACTION,
  },
  // Moagem e britagem (HFMI, GMIL, RODM, SAGM, CRSH/SHHD, JAW1, GYRA, HPGR)
  se1: {
    label: 'Seleção específica a 1 mm (SE1)',
    help: 'Taxa específica de quebra por energia em 1 mm no modelo Herbst-Fuerstenau.',
    unit: 't/kWh',
  },
  zeta1: {
    label: 'Parâmetro ζ1',
    help: 'Coeficiente linear de ln(d) na função de seleção Herbst-Fuerstenau.',
    unit: 'sem unidade',
  },
  zeta2: {
    label: 'Parâmetro ζ2',
    help: 'Coeficiente quadrático de ln(d) (negativo representa queda em partículas grossas).',
    unit: 'sem unidade',
  },
  delta: {
    label: 'Expoente δ de φ',
    help: 'Variação do parâmetro φ com o tamanho da partícula mãe (0 = normalizável).',
    unit: 'sem unidade',
  },
  phi5: {
    label: 'Fração de finos (φ5)',
    help: 'Valor de φ da função de quebra de Austin na referência de 5 mm.',
    unit: FRACTION,
  },
  a_per_min: {
    label: 'Taxa de seleção a 1 mm (A)',
    help: 'Taxa específica de quebra a 1 mm no modelo de Austin.',
    unit: '1/min',
  },
  alpha: {
    label: 'Expoente de seleção (α)',
    help: 'Inclinação da função de seleção de Austin para partículas finas.',
    unit: 'sem unidade',
  },
  mu_mm: {
    label: 'Tamanho de pico (μ)',
    help: 'Tamanho característico onde a taxa de quebra de Austin atinge o máximo.',
    unit: 'mm',
  },
  lambda_sel: {
    label: 'Expoente de queda (Λ)',
    help: 'Quão rapidamente a taxa de seleção cai para partículas maiores que μ.',
    unit: 'sem unidade',
  },
  allow_overfilling: {
    label: 'Efeito de sobre-enchimento',
    help: 'Reduz a taxa de quebra quando a vazão de sólidos excede a referência.',
    unit: 'sim/não',
  },
  grate_model: {
    label: 'Pós-classificação na grelha',
    help: 'Modelo de retenção interna na descarga do moinho (none, logistic, rosin_rammler, lynch).',
    unit: 'texto',
  },
  grate_d50_um: {
    label: 'Corte da grelha (d50)',
    help: 'Tamanho de corte interno na descarga do moinho.',
    unit: 'µm',
  },
  grate_si: {
    label: 'Nitidez da grelha (SI)',
    help: 'Índice de nitidez SI = d25/d75 da grelha interna.',
    unit: FRACTION,
  },
  velocity_coeff: {
    label: 'Coeficiente de velocidade (c)',
    help: 'Redução exponencial da velocidade longitudinal com o tamanho no moinho de barras.',
    unit: '1/mm',
  },
  mu_test_mm: {
    label: 'μ no moinho de ensaio',
    help: 'Tamanho característico μ obtido em moinho piloto para escalonamento SAG.',
    unit: 'mm',
  },
  jk_a: {
    label: 'Parâmetro JKMRC A',
    help: 'Valor máximo assintótico de t10 (%) no ensaio de impacto.',
    unit: '%',
  },
  jk_b: {
    label: 'Parâmetro JKMRC b',
    help: 'Sensibilidade de t10 à energia específica de impacto.',
    unit: 't/kWh',
  },
  attrition_da_mm: {
    label: 'Tamanho de atrição (da)',
    help: 'Tamanho máximo dos produtos gerados por abrasão/atrição no moinho SAG.',
    unit: 'mm',
  },
  ta_abrasion: {
    label: 'Parâmetro de abrasão (ta)',
    help: 'Resistência do minério à abrasão (JKMRC).',
    unit: 'sem unidade',
  },
  mill_diameter_m: {
    label: 'Diâmetro do moinho (Dm)',
    help: 'Diâmetro interno útil dentro dos revestimentos.',
    unit: 'm',
  },
  belly_length_m: {
    label: 'Comprimento cilíndrico',
    help: 'Comprimento efetivo da parte cilíndrica (belly) do moinho SAG.',
    unit: 'm',
  },
  centerline_length_m: {
    label: 'Comprimento linha de centro',
    help: 'Distância total entre os munhões incluindo as tampas cônicas.',
    unit: 'm',
  },
  trunnion_diameter_m: {
    label: 'Diâmetro do munhão (Dt)',
    help: 'Diâmetro da abertura de alimentação/descarga do moinho.',
    unit: 'm',
  },
  total_fill_pct: {
    label: 'Enchimento total (Jt)',
    help: 'Percentual do volume interno ocupado por bolas + minério.',
    unit: '%',
  },
  ball_fill_pct: {
    label: 'Enchimento de bolas (Jb)',
    help: 'Percentual do volume interno ocupado por bolas de aço (0 = moinho AG).',
    unit: '%',
  },
  ball_size_mm: {
    label: 'Diâmetro das bolas',
    help: 'Tamanho nominal das bolas de aço de reposição.',
    unit: 'mm',
  },
  critical_speed_pct: {
    label: 'Velocidade crítica (%)',
    help: 'Percentual da velocidade crítica de centrifugação.',
    unit: '%',
  },
  grate_size_mm: {
    label: 'Abertura da grelha',
    help: 'Abertura dos rasgos da grelha de descarga do moinho SAG.',
    unit: 'mm',
  },
  e_min_inf_j_kg: {
    label: 'Energia limite (E_min,∞)',
    help: 'Energia específica mediana mínima de fratura de partículas grandes (Tavares-King).',
    unit: 'J/kg',
  },
  dp0_mm: {
    label: 'Tamanho característico (dp0)',
    help: 'Escala de tamanho na correlação de resistência de Tavares-King.',
    unit: 'mm',
  },
  phi_tavares: {
    label: 'Expoente de Tavares-King (φ)',
    help: 'Inclinação do aumento de resistência à fratura com a redução de tamanho.',
    unit: 'sem unidade',
  },
  crusher_type: {
    label: 'Tipo de britador cônico',
    help: 'Padrão (standard / CRSH) ou cabeça curta (short_head / SHHD).',
    unit: 'texto',
  },
  css_m: {
    label: 'Abertura fechada (CSS)',
    help: 'Closed Side Setting do britador cônico em metros.',
    unit: 'm',
  },
  fines_fraction: {
    label: 'Proporção de finos (K)',
    help: 'Fração de finos gerados a cada evento de britagem.',
    unit: FRACTION,
  },
  k1_factor: {
    label: 'Fator K1/CSS',
    help: 'Razão entre o limite inferior de britagem K1 e o CSS.',
    unit: 'multiplicador',
  },
  k2_factor: {
    label: 'Fator K2/CSS',
    help: 'Razão entre o limite superior de britagem K2 e o CSS.',
    unit: 'multiplicador',
  },
  oss_m: {
    label: 'Abertura aberta (OSS)',
    help: 'Open Side Setting do britador de mandíbulas ou giratório em metros.',
    unit: 'm',
  },
  product_type: {
    label: 'Tipo de produto (passante OSS)',
    help: 'Fração passante no tamanho igual ao OSS (curva padrão Nordberg).',
    unit: FRACTION,
  },
  grinding_pressure_mpa: {
    label: 'Pressão específica (Fsp)',
    help: 'Força específica de prensagem nos rolos da HPGR.',
    unit: 'N/mm²',
  },
  critical_nip_angle_deg: {
    label: 'Ângulo de agarre (αc)',
    help: 'Ângulo crítico de início da zona de compressão entre os rolos.',
    unit: '°',
  },
  mu_nip: {
    label: 'Parâmetro μ (pré-britagem)',
    help: 'Razão característica da seleção na zona de nipping da HPGR.',
    unit: 'sem unidade',
  },
  lambda_nip: {
    label: 'Expoente λ (pré-britagem)',
    help: 'Nitidez da seleção na zona de pré-britagem da HPGR.',
    unit: 'sem unidade',
  },
  kappa_ref: {
    label: 'Parâmetro κ (compressão)',
    help: 'Escala energética da zona de compressão de leito no ensaio piloto.',
    unit: 'mm·N/mm²',
  },
  alpha_comp: {
    label: 'Expoente α (compressão)',
    help: 'Inclinação da função de seleção na zona de compressão.',
    unit: 'sem unidade',
  },
  phi_comp: {
    label: 'Quebra compressão (φ′)',
    help: 'Parcela de finos na função de quebra da zona de compressão.',
    unit: FRACTION,
  },
  gamma_comp: {
    label: 'Quebra compressão (γ′)',
    help: 'Expoente dos finos na zona de compressão.',
    unit: 'sem unidade',
  },
  beta_comp: {
    label: 'Quebra compressão (β′)',
    help: 'Expoente dos grossos na zona de compressão.',
    unit: 'sem unidade',
  },
  test_roll_diameter_m: {
    label: 'Diâmetro dos rolos piloto',
    help: 'Diâmetro da prensa piloto usada na calibração dos parâmetros.',
    unit: 'm',
  },
  capacity_factor_fm: {
    label: 'Fator de capacidade (fm)',
    help: 'Constante específica de capacidade da prensa obtida em ensaio.',
    unit: 'sem unidade',
  },
  power_factor_fp: {
    label: 'Fator de potência (fp)',
    help: 'Consumo específico de energia por tonelada prensada.',
    unit: 'kWh/t',
  },
  // Desaguamento (DWSC, KYNC, FILT)
  ultimate_moisture_pct: {
    label: 'Umidade residual limite (Wn0)',
    help: 'Menor umidade atingível pelo material na peneira desaguadora.',
    unit: '%',
  },
  frequency_rpm: {
    label: 'Frequência de vibração',
    help: 'Rotação dos motovibradores da peneira desaguadora.',
    unit: 'rpm',
  },
  amplitude_mm: {
    label: 'Amplitude de vibração',
    help: 'Meio curso da vibração da peneira desaguadora.',
    unit: 'mm',
  },
  vibration_angle_deg: {
    label: 'Ângulo de vibração (ξ)',
    help: 'Ângulo da linha de ação vibratória em relação à superfície da tela.',
    unit: '°',
  },
  diameter_m: {
    label: 'Diâmetro do espessador',
    help: 'Diâmetro interno do tanque de sedimentação (Kynch).',
    unit: 'm',
  },
  terminal_velocity_m_s: {
    label: 'Velocidade terminal (Vt)',
    help: 'Velocidade de sedimentação de um floco isolado na equação de Wilhelm-Naide.',
    unit: 'm/s',
  },
  alpha_terms: {
    label: 'Coeficientes α (Wilhelm-Naide)',
    help: 'Termos α da equação estendida de velocidade de sedimentação impedida.',
    unit: 'sem unidade',
  },
  beta_terms: {
    label: 'Expoentes β (Wilhelm-Naide)',
    help: 'Expoentes β (> 1) da equação estendida de Wilhelm-Naide.',
    unit: 'sem unidade',
  },
  cake_solids_percent: {
    label: '% de sólidos na torta',
    help: 'Teor de sólidos em massa na torta descarregada pelo filtro.',
    unit: '% em massa',
  },
  // Gravíticos (DMCY, DRUM, WOCY, BAUJ, SHAK, SPIR, CONE, KNEL)
  cutpoint_density_t_m3: {
    label: 'Densidade de corte alvo',
    help: 'Densidade nominal de separação entre leves (floats) e pesados (sinks).',
    unit: 't/m³',
  },
  cutpoint_model: {
    label: 'Modelo de deslocamento do corte',
    help: 'Correlação para variação do corte com o tamanho da partícula.',
    unit: 'texto',
  },
  stages: {
    label: 'Número de estágios',
    help: 'Quantidade de estágios em série no ciclone somente água (1 ou 2).',
    unit: 'unidades',
  },
  water_to_tailings_pct: {
    label: 'Água ao rejeito (%)',
    help: 'Percentual da água que acompanha a fração leve na mesa concentradora.',
    unit: '%',
  },
  inner_splitter: {
    label: 'Cortador interno (R1)',
    help: 'Posição radial relativa do cortador de concentrado (0 = borda interna, 1 = externa).',
    unit: FRACTION,
  },
  outer_splitter: {
    label: 'Cortador externo (R2)',
    help: 'Posição radial relativa do cortador de misto (igual a R1 desativa misto).',
    unit: FRACTION,
  },
  stratification_alpha: {
    label: 'Constante de estratificação (α)',
    help: 'Intensidade da estratificação por densidade ou susceptibilidade magnética.',
    unit: 'm³/kg',
  },
  configuration: {
    label: 'Configuração da pilha',
    help: 'Arranjo dos estágios do cone de Reichert (ex.: SV, DSV, 4DSV, 2DSVSV).',
    unit: 'texto',
  },
  slot_positions: {
    label: 'Posições dos cortadores (slots)',
    help: 'Abertura de 1 a 9 para cada estágio do cone de Reichert.',
    unit: 'sem unidade',
  },
  middling_stages: {
    label: 'Estágios para o misto',
    help: 'Número de estágios inferiores cujo produto vai para a saída de mistos.',
    unit: 'unidades',
  },
  poc_x: {
    label: 'Polo X do cortador (POC1)',
    help: 'Coordenada horizontal do ponto focal de calibração da vazão no slot.',
    unit: 't/h',
  },
  poc_y: {
    label: 'Polo Y do cortador (POC2)',
    help: 'Coordenada vertical do ponto focal de calibração da vazão no slot.',
    unit: 't/h',
  },
  slot_slope: {
    label: 'Inclinação do slot (SLOPE)',
    help: 'Sensibilidade da recuperação mássica do cone à abertura do slot.',
    unit: 'sem unidade',
  },
  max_heavy_recovery_pct: {
    label: 'Recuperação máxima de pesados',
    help: 'Recuperação máxima (%) da espécie mais densa no concentrador Knelson.',
    unit: '%',
  },
  fine_middling_recovery_pct: {
    label: 'Recuperação de finos mistos',
    help: 'Recuperação (%) dos finos da segunda espécie mais densa.',
    unit: '%',
  },
  concentrate_kg_per_l_water: {
    label: 'Concentração no concentrado',
    help: 'Razão mássica de sólidos por litro de água no concentrado Knelson.',
    unit: 'kg/L',
  },
  // Magnéticos e flotação (WDM2, JNES, KLIM, FLTK)
  gv50: {
    label: 'Teor magnético de corte (Gv50)',
    help: 'Fração volumétrica de mineral magnético para 50% de recuperação.',
    unit: FRACTION,
  },
  bypass_size_coeff: {
    label: 'Coeficiente de tamanho do bypass',
    help: 'Quão rapidamente o arraste mecânico cai com o aumento do tamanho da partícula.',
    unit: '1/mm',
  },
  water_to_tailings: {
    label: 'Água ao rejeito',
    help: 'Fração da água direcionada ao rejeito não-magnético.',
    unit: FRACTION,
  },
  magnetic_grade_by_species: {
    label: 'Teor magnético por espécie',
    help: 'Fração volumétrica (0 a 1) de fase magnética em cada espécie do projeto.',
    unit: FRACTION,
  },
  cut_height_mag: {
    label: 'Corte magnético primário (hs1)',
    help: 'Altura relativa do corte magnético no separador Jones WHIMS.',
    unit: FRACTION,
  },
  cut_height_flush: {
    label: 'Corte de lavagem (hs2)',
    help: 'Altura relativa do corte de lavagem que separa concentrado e misto.',
    unit: FRACTION,
  },
  susceptibility_by_species: {
    label: 'Susceptibilidade por espécie',
    help: 'Susceptibilidade magnética relativa de cada espécie (maior = mais magnética).',
    unit: 'sem unidade',
  },
  water_to_middlings: {
    label: 'Água aos mistos',
    help: 'Fração da água direcionada à corrente de mistos do separador Jones WHIMS.',
    unit: FRACTION,
  },
  gas_holdup_pct: {
    label: 'Retenção de ar (%)',
    help: 'Percentual do volume da célula ocupado por bolhas de ar.',
    unit: '%',
  },
  concentrate_solids_pct: {
    label: '% de sólidos na espuma',
    help: 'Teor de sólidos em massa na espuma/concentrado de flotação.',
    unit: '% em massa',
  },
  max_recovery_pct: {
    label: 'Recuperação máxima R∞ (%)',
    help: 'Recuperação assintótica de Klimpel por espécie.',
    unit: '%',
  },
  aeration_rate_m3_min_m3: {
    label: 'Taxa específica de aeração',
    help: 'Vazão de ar por minuto e por m³ de volume da célula.',
    unit: '1/min',
  },
  froth_transmission: {
    label: 'Transmissão da espuma (γ)',
    help: 'Fração das partículas aderidas às bolhas que atravessam a camada de espuma.',
    unit: FRACTION,
  },
  bubble_size_mm: {
    label: 'Diâmetro das bolhas',
    help: 'Tamanho médio Sauter das bolhas de ar na polpa.',
    unit: 'mm',
  },
  bubble_residence_s: {
    label: 'Residência das bolhas (τb)',
    help: 'Tempo médio de permanência das bolhas na zona de coleta.',
    unit: 's',
  },
  d_max_recovery_um: {
    label: 'Tamanho ótimo de flotação',
    help: 'Tamanho de partícula com maior probabilidade de coleta (King).',
    unit: 'µm',
  },
  d_max_floatable_um: {
    label: 'Maior tamanho flotável',
    help: 'Limite superior de tamanho acima do qual a flotabilidade cai a zero.',
    unit: 'µm',
  },
  rate_per_s: {
    label: 'Constante cinética de King (k)',
    help: 'Constante cinética específica por espécie no modelo distribuído de King.',
    unit: 'm/s',
  },
};

/** Parâmetros de tamanho de pelota: gravados em µm, mostrados em cm. */
export const PELLET_SIZES = new Set(['d63_um', 'lower_cut_um', 'upper_cut_um']);
