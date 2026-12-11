/**
 * Ícones dos equipamentos: traço de 1.6 em grade 32×32, cor herdada do texto.
 * Blocos em paralelo reutilizam o desenho com uma segunda unidade atrás.
 */
const GLYPHS = {
  mixer: <path d="M4 7h8l6 9h10M4 25h8l6-9M24 12l4 4-4 4" />,
  splitter: <path d="M4 16h10l6-9h8M14 16l6 9h8M24 3l4 4-4 4M24 21l4 4-4 4" />,
  ballMill: (
    <>
      <rect x="7" y="8" width="18" height="16" rx="2" />
      <path d="M2 16h5M25 16h5M10 8v16M22 8v16" />
      <circle cx="14" cy="20" r="1.8" />
      <circle cx="18.5" cy="19.5" r="1.8" />
      <circle cx="16" cy="16" r="1.8" />
    </>
  ),
  verticalMill: (
    <>
      <path d="M10 8h12v17l-3 4h-6l-3-4zM16 3v21" />
      <path d="M12 12l8 3M12 17l8 3M12 22l8 3" />
      <rect x="13" y="2" width="6" height="3" />
    </>
  ),
  crusher: (
    <>
      <path d="M5 5h22l-7 20h-8zM16 5v13" />
      <path d="M11 22l5-9 5 9z" />
      <path d="M13 29h6" />
    </>
  ),
  hpgr: (
    <>
      <circle cx="10" cy="17" r="7" />
      <circle cx="22" cy="17" r="7" />
      <circle cx="10" cy="17" r="1.5" />
      <circle cx="22" cy="17" r="1.5" />
      <path d="M12 3h8l-3 7h-2zM16 24v6" />
    </>
  ),
  cyclone: <path d="M9 4h14v8l-5 15h-4L9 12zM9 12h14M16 4V1M9 7H3M14 27v3h4v-3" />,
  screen: (
    <>
      <path d="M3 9l26 10M3 14l26 10M3 9v5M29 19v5" />
      <path d="M8 13v3M13 15v3M18 17v3M23 19v3M10 26v4M18 28v2M7 4h4" />
    </>
  ),
  rollerScreen: (
    <>
      <circle cx="6" cy="10" r="3" />
      <circle cx="13.5" cy="14" r="3" />
      <circle cx="21" cy="18" r="3" />
      <circle cx="28" cy="22" r="2.5" />
      <path d="M6 20v6M16 24v5M27 28v2M3 4h6" />
    </>
  ),
  spiral: (
    <>
      <path d="M16 2v28M11 30h10M12 3h8" />
      <path d="M16 6c7 0 11 2 11 4s-5 3-11 3M16 13c-7 0-11 2-11 4s5 3 11 3M16 20c7 0 11 2 11 4s-5 3-11 3" />
    </>
  ),
  magnetic: <path d="M7 5v11a9 9 0 0018 0V5h-6v11a3 3 0 01-6 0V5zM7 10h6M19 10h6" />,
  flotation: (
    <>
      <path d="M5 10v17h22V10M5 10c4-3 7 2 11-1s7 2 11-1M16 3v18M12 23h8" />
      <circle cx="10.5" cy="19" r="1.6" />
      <circle cx="21" cy="16" r="2" />
      <circle cx="22" cy="22" r="1.2" />
    </>
  ),
  thickener: <path d="M3 8h26v8l-13 9-13-9zM16 4v17M9 17h14M16 25v5M3 12h26" />,
  separator: (
    <>
      <path d="M16 3v10M6 29l10-16 10 16" />
      <circle cx="9" cy="14" r="2.2" />
      <rect x="21" y="11" width="4.5" height="4.5" />
    </>
  ),
  disc: (
    <>
      <ellipse cx="16" cy="13" rx="13" ry="7" transform="rotate(-18 16 13)" />
      <circle cx="12" cy="16" r="2" />
      <circle cx="18" cy="14" r="2.4" />
      <circle cx="22" cy="10" r="1.6" />
      <path d="M16 20v9M10 29h12" />
    </>
  ),
  generic: <rect x="6" y="6" width="20" height="20" rx="3" />,
};

type Glyph = keyof typeof GLYPHS;

const BY_TYPE: Record<string, Glyph> = {
  'core.mixer': 'mixer',
  'core.splitter': 'splitter',
  'core.slurry_pump': 'mixer',
  'custom.separator': 'generic',
  'grinding.ball_mill_pbm': 'ballMill',
  'grinding.ball_mill_hf': 'ballMill',
  'grinding.ball_mill_austin': 'ballMill',
  'grinding.rod_mill': 'ballMill',
  'grinding.sag_mill': 'ballMill',
  'grinding.vertical_mill': 'verticalMill',
  'grinding.partition_cyclone': 'cyclone',
  'grinding.plitt_cyclone': 'cyclone',
  'classification.cyclone_battery': 'cyclone',
  'classification.partition_battery': 'cyclone',
  'classification.plitt_modsim': 'cyclone',
  'classification.cyclone_density': 'cyclone',
  'classification.elutriator': 'cyclone',
  'classification.screen': 'screen',
  'classification.screen_bank': 'screen',
  'classification.ideal_screen': 'screen',
  'classification.karra_screen': 'screen',
  'classification.kinetic_screen': 'screen',
  'classification.rogers_screen': 'screen',
  'comminution.whiten_crusher': 'crusher',
  'comminution.cone_crusher': 'crusher',
  'comminution.jaw_crusher': 'crusher',
  'comminution.gyratory_crusher': 'crusher',
  'comminution.hpgr': 'hpgr',
  'comminution.hpgr_modsim': 'hpgr',
  'concentration.gravity': 'spiral',
  'concentration.spiral_bank': 'spiral',
  'concentration.spiral_modsim': 'spiral',
  'concentration.dense_medium_cyclone': 'cyclone',
  'concentration.water_only_cyclone': 'cyclone',
  'concentration.dense_medium_drum': 'separator',
  'concentration.baum_jig': 'separator',
  'concentration.shaking_table': 'separator',
  'concentration.reichert_cone': 'spiral',
  'concentration.knelson': 'separator',
  'concentration.magnetic': 'magnetic',
  'concentration.magnetic_bank': 'magnetic',
  'concentration.wet_drum_magnetic': 'magnetic',
  'concentration.jones_whims': 'magnetic',
  'concentration.flotation': 'flotation',
  'concentration.flotation_cell': 'flotation',
  'concentration.flotation_lines': 'flotation',
  'concentration.flotation_klimpel': 'flotation',
  'concentration.flotation_king': 'flotation',
  'beneficiation.species_split': 'separator',
  'dewatering.thickener': 'thickener',
  'dewatering.kynch_thickener': 'thickener',
  'dewatering.dewatering_screen': 'screen',
  'dewatering.filter': 'thickener',
  'pelletizing.balling_disc': 'disc',
  'pelletizing.roller_screen': 'rollerScreen',
};

const IN_PARALLEL = new Set([
  'classification.cyclone_battery',
  'classification.partition_battery',
  'classification.screen_bank',
  'concentration.spiral_bank',
  'concentration.magnetic_bank',
  'concentration.flotation_lines',
]);

export const glyphFor = (type: string): Glyph => BY_TYPE[type] ?? 'generic';

export const GLYPH_NAMES: [string, string][] = [
  ['mixer', 'Misturador'],
  ['splitter', 'Divisor'],
  ['separator', 'Separador'],
  ['ballMill', 'Moinho de bolas'],
  ['verticalMill', 'Moinho vertical'],
  ['crusher', 'Britador'],
  ['hpgr', 'Prensa de rolos'],
  ['cyclone', 'Ciclone'],
  ['screen', 'Peneira'],
  ['rollerScreen', 'Peneira de rolos'],
  ['spiral', 'Espiral'],
  ['magnetic', 'Magnético'],
  ['flotation', 'Flotação'],
  ['thickener', 'Espessador'],
  ['disc', 'Disco'],
  ['generic', 'Caixa'],
];

export function EquipmentIcon({
  type,
  size = 28,
  icon,
  color,
}: {
  type: string;
  size?: number;
  icon?: string | undefined;
  color?: string | undefined;
}) {
  const glyph = icon && icon in GLYPHS ? GLYPHS[icon as Glyph] : GLYPHS[glyphFor(type)];
  return (
    <svg
      className="equipment-icon"
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      style={color ? { color } : undefined}
    >
      {IN_PARALLEL.has(type) ? (
        <>
          <g transform="translate(9 1) scale(0.72)" opacity="0.45" strokeWidth="2">
            {glyph}
          </g>
          <g transform="translate(0 7) scale(0.76)" strokeWidth="2">
            {glyph}
          </g>
        </>
      ) : (
        glyph
      )}
    </svg>
  );
}

/** Ordem e títulos dos grupos da paleta. */
export const GROUPS: [string, string[]][] = [
  [
    'Britagem e moagem',
    ['comminution.', 'grinding.ball', 'grinding.rod', 'grinding.sag', 'grinding.vertical'],
  ],
  ['Classificação', ['classification.', 'grinding.partition', 'grinding.plitt']],
  ['Concentração', ['concentration.', 'beneficiation.']],
  ['Desaguamento', ['dewatering.']],
  ['Pelotização', ['pelletizing.']],
  ['Fluxo e personalizados', ['core.', 'custom.']],
  ['Meus modelos', ['usuario.']],
];

export function grouped<T extends { type: string }>(types: T[]): [string, T[]][] {
  const rest = new Set(types);
  const groups = GROUPS.map(([title, prefixes]): [string, T[]] => {
    const found = types.filter((t) => prefixes.some((p) => t.type.startsWith(p)));
    found.forEach((t) => rest.delete(t));
    return [title, found];
  });
  groups.push(['Outros (plugins)', [...rest]]);
  return groups.filter(([, found]) => found.length > 0);
}
