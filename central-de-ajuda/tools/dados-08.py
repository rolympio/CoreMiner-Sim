"""Gera o projeto da aula 08 e a medição sintética (circuito aberto, ciclone Plitt isolado). Uso: .venv/Scripts/python central-de-ajuda/tools/dados-08.py"""
import json
import sys

from coreminer.equipment import load_equipment_types
from coreminer.example import example_project
from coreminer.project import Project, simulate

sys.stdout.reconfigure(encoding='utf-8')
SOL = [[4], [5], [4], [3], [2.4], [1.6]]
WATER = float(sys.argv[1]) if len(sys.argv) > 1 else 50.0
spec = load_equipment_types()['grinding.plitt_cyclone']
def proj(**f):
    p = example_project().model_dump(mode='json')
    p['name'] = 'Calibração do ciclone Plitt (aula 08)'
    p['units'] = [{'id': 'ciclone', 'type': spec.type_id, 'params': {**spec.example_params(6), **f}, 'position': {'x': 300, 'y': 120}, 'appearance': {'icon': '', 'color': '', 'flipped': False}, 'model_version': spec.version}]
    p['connections'] = []
    p['feeds'] = [{'target': {'unit': 'ciclone', 'port': 'feed'}, 'solids_tph': SOL, 'water_tph': WATER}]
    p['measurements'] = []
    return p
truth = proj(d50_factor=1.4, split_factor=0.9, sharpness_factor=1.1)
r = simulate(Project.model_validate(truth))
print('warnings verdade:', r.warnings)
u = next(s for s in r.streams if s.source.port == 'underflow')
med = [round(x, 1) for x in u.passing_percent]
print('MEDIDO', med, 'água ao underflow', round(u.water_tph / WATER, 2))
base = proj()
print('warnings base:', simulate(Project.model_validate(base)).warnings)
json.dump(base, open('central-de-ajuda/projetos/08-inicial.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
json.dump({'passing_percent': med, 'water_to_underflow': round(u.water_tph / WATER, 2), 'verdade': {'F1': 1.4, 'F2': 0.9, 'F3': 1.1}}, open('central-de-ajuda/projetos/08-medicao-sintetica.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
