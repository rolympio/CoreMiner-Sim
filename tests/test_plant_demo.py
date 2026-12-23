import pytest

from coreminer.plant.balance import two_product_balance
from coreminer.plant.demo import didactic_request
from coreminer.plant.export import build_xlsx
from coreminer.plant.study import run_plant_study


def test_didactic_case_runs_end_to_end() -> None:
    s = run_plant_study(didactic_request())
    assert s.request.criteria.annual_feed_t == 3_500_000
    # o simulador do CoreMiner precisa concordar com o balanço de dois produtos independente
    conc = next(
        x for x in s.simulation.streams if x.is_product and x.source.unit == "filtro"
        and x.source.port == "underflow"
    )  # fmt: skip
    feed_fe = 41.94  # teor da alimentação do circuito de exemplo (hematita 69,9% Fe)
    ref = two_product_balance(
        500, feed_fe, conc.fe_percent or 0.0, (conc.fe_recovery_percent or 0.0) / 100
    )
    assert conc.solids_tph == pytest.approx(ref.concentrate_tph, rel=0.01)
    # Bond cobre britador e moinho; benchmark em USD; sem preço inventado
    assert {i.tag for i in s.energy.items} >= {"britador", "moinho"}
    assert s.energy.annual_kwh > 0
    assert s.benchmark is not None
    assert s.benchmark.capital_usd > 0
    assert s.capex_total == 0
    assert s.request.currency == "BRL"
    assert {x.tag for x in s.sheets} >= {"britador", "moinho"}  # as demais são fichas de processo
    assert build_xlsx(s)[:2] == b"PK"


def test_other_demos_run_and_list_gaps() -> None:
    from io import BytesIO

    from openpyxl import load_workbook

    from coreminer.plant.demo import grinding_request, pelletizing_request
    from coreminer.plant.export import build_xlsx
    from coreminer.plant.study import run_plant_study

    g = run_plant_study(grinding_request())
    assert g.energy.annual_kwh > 0
    assert "moinho" in {e.tag for e in g.energy.items}
    p = run_plant_study(pelletizing_request())
    assert p.energy.annual_kwh == 0
    assert set(p.missing_power) == {"retorno", "alimentador", "disco", "peneira"}
    mem = load_workbook(BytesIO(build_xlsx(g)))["35 Memória de cálculo"]
    assert mem["A2"].value == "Alimentação anual"
    assert mem["C2"].value == g.request.criteria.annual_feed_t
