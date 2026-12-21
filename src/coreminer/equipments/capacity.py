from collections.abc import Mapping

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.equipments.iron_ore import _unit
from coreminer.stream import Stream


class CapacityParams(EquipmentParams):
    rated_solids_tph: float = _unit(
        "Capacidade nominal de sólidos por unidade (0 = não informada)", "t/h", default=0.0, ge=0
    )
    rated_pulp_m3h: float = _unit(
        "Capacidade nominal de polpa por unidade (0 = não informada)", "m³/h", default=0.0, ge=0
    )


class ParallelCapacityParams(CapacityParams):
    units_in_parallel: int = _unit("Número de unidades em paralelo", "-", default=1, ge=1, le=200)


class CapacityEquipment[P: CapacityParams](Equipment[P]):
    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        p = self.params
        count = p.units_in_parallel if isinstance(p, ParallelCapacityParams) else 1
        feed = inputs["feed"]
        solids = feed.solids_total_tph / count
        pulp = feed.pulp_volume_m3h / count
        values = {
            "Sólidos por unidade (t/h)": solids,
            "Polpa por unidade (m³/h)": pulp,
        }
        if p.rated_solids_tph:
            values["Capacidade total de sólidos (t/h)"] = count * p.rated_solids_tph
            values["Utilização de sólidos (%)"] = 100 * solids / p.rated_solids_tph
        if p.rated_pulp_m3h:
            values["Capacidade total de polpa (m³/h)"] = count * p.rated_pulp_m3h
            values["Utilização hidráulica (%)"] = 100 * pulp / p.rated_pulp_m3h
        return values

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        values = self.indicators(inputs)
        return [
            f"{label} acima da capacidade nominal ({values[label]:.2f}%)."
            for label in ("Utilização de sólidos (%)", "Utilização hidráulica (%)")
            if values.get(label, 0) > 100
        ]
