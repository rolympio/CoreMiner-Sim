"""Pedidos de exemplo compartilhados pelos testes da síntese de concentração."""

from coreminer.design.concentration_schema import ConcentrationRequest

_SIZES_PERCENT = [5.0, 15, 20, 20, 10, 10, 10, 6, 4]


def itabirito_request(**over: object) -> ConcentrationRequest:
    """500 t/h, 60% hematita (41,94% Fe), alvo 67% Fe e 1,5% SiO2, P80 45 µm, Wi 12 (origem D)."""
    base: dict[str, object] = {
        "apertures_um": [25000.0, 12500.0, 6300.0, 2000.0, 1000.0, 500.0, 150.0, 45.0],
        "species": [
            {"id": "hematita", "density_t_m3": 5.26, "fe_percent": 69.9, "sio2_percent": 0},
            {"id": "quartzo", "density_t_m3": 2.65, "fe_percent": 0, "sio2_percent": 100},
        ],
        "feed_solids_tph": [[5.0 * s * 0.6, 5.0 * s * 0.4] for s in _SIZES_PERCENT],
        "feed_solids_percent": 60.0,
        "bond_wi_kwh_t": {"value": 12.0, "origin": "D"},
        "min_fe_percent": 67.0,
        "max_sio2_percent": 1.5,
        "product_p80_um": 45.0,
    }
    base.update(over)
    return ConcentrationRequest.model_validate(base)


def wide_grid_body(n_apertures: int) -> dict[str, object]:
    """Corpo com `n_apertures` peneiras e Fe 70 % (rejeição precoce, instantânea)."""
    body = itabirito_request(min_fe_percent=70.0).model_dump(mode="json")
    body["apertures_um"] = [25000.0 / 1.2**i for i in range(n_apertures)]
    body["feed_solids_tph"] = [[1.0, 1.0] for _ in range(n_apertures + 1)]
    return body
