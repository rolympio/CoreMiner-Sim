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
};

/** Parâmetros de tamanho de pelota: gravados em µm, mostrados em cm. */
export const PELLET_SIZES = new Set(['d63_um', 'lower_cut_um', 'upper_cut_um']);
