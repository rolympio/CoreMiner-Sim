"""Caso didático de 500 t/h: circuito de minério de ferro do CoreMiner com a alimentação escalada.

Todos os parâmetros econômicos e de energia abaixo são hipóteses (origem D), sem dado de planta.
Nenhum preço é embutido: os equipamentos aparecem na lista de itens que precisam de cotação.
"""

import numpy as np

from coreminer.example import example_project, iron_ore_project, pelletizing_project
from coreminer.plant.study import PlantStudyRequest

# Hipóteses de engenharia (origem D), não medidas: ajuste com ensaios de laboratório.
ASSUMED_WI_KWH_T = {"britador": 12.0, "moinho": 14.0}


def didactic_request() -> PlantStudyRequest:
    project = iron_ore_project()
    k = 500.0 / 300.0  # o exemplo alimenta 300 t/h; as vazões são escaladas, não recalibradas
    for feed in project.feeds:
        feed.solids_tph = (np.array(feed.solids_tph) * k).tolist()
        feed.water_tph *= k
    return PlantStudyRequest.model_validate(
        {
            "project": project.model_dump(mode="json"),
            "criteria": {
                "nominal_tph": {"value": 500.0, "origin": "D"},
                "effective_hours_per_year": 7000,
            },
            "drive_efficiency": 0.95,
            "currency": "BRL",
            "installation_factor": 0.0,
            "bond_wi_kwh_t": ASSUMED_WI_KWH_T,
            "benchmark_model": "flot1",
            "benchmark_index": 911.9,  # = base de 1989: o resultado sai em US$ de 1989
            "study_name": "Caso didático 500 t/h (minério de ferro)",
            "location": "Brasil, Espírito Santo",
        }
    )


def grinding_request() -> PlantStudyRequest:
    """Moagem + ciclone do exemplo (100 t/h). Wi de Bond do moinho é hipótese (origem D)."""
    return PlantStudyRequest.model_validate(
        {
            "project": example_project().model_dump(mode="json"),
            "criteria": {
                "nominal_tph": {"value": 100.0, "origin": "D"},
                "effective_hours_per_year": 7000,
            },
            "drive_efficiency": 0.95,
            "currency": "BRL",
            "bond_wi_kwh_t": {"moinho": 13.0},
            "study_name": "Caso didático: moagem em circuito fechado (100 t/h)",
            "location": "Brasil",
        }
    )


def pelletizing_request() -> PlantStudyRequest:
    """Pelotização a frio do exemplo: nenhum equipamento publica potência (lacuna listada)."""
    return PlantStudyRequest.model_validate(
        {
            "project": pelletizing_project().model_dump(mode="json"),
            "criteria": {
                "nominal_tph": {"value": 100.0, "origin": "D"},
                "effective_hours_per_year": 7000,
            },
            "drive_efficiency": 0.95,
            "currency": "BRL",
            "study_name": "Caso didático: pelotização a frio (100 t/h)",
            "location": "Brasil",
        }
    )
