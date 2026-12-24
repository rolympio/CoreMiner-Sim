"""Perfil regional: pacote de dados locais (tarifa, pessoal, OPEX, CAPEX adicional) reutilizável.

O perfil é um arquivo do usuário com fontes e datas; nada é embutido no código. A requisição
sempre prevalece: cada chave informada nela substitui a do perfil por inteiro.
"""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

# Campos do PlantStudyRequest que um perfil pode fornecer (o projeto e os critérios são do estudo).
PROFILE_KEYS = frozenset(
    {
        "tariff",
        "electricity_price_per_kwh",
        "prices",
        "personnel",
        "opex_items",
        "capex_adders",
        "capex_uncertainty",
        "installation_factor",
        "drive_efficiency",
    }
)


class RegionalProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    location: str = Field(min_length=1)
    currency: str = Field(min_length=3, max_length=3)
    description: str = ""
    # Os adicionais de CAPEX já incluem a instalação: o fator de instalação duplicaria o custo.
    installation_in_adders: bool = False
    defaults: dict[str, Any] = {}
    pending: list[str] = []  # dados que o perfil ainda não tem

    def model_post_init(self, _context: object) -> None:
        unknown = set(self.defaults) - PROFILE_KEYS
        if unknown:
            raise ValueError(f"chaves não permitidas no perfil: {sorted(unknown)}")


def load_profile(path: str | Path) -> RegionalProfile:
    return RegionalProfile.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


def apply_profile(profile: RegionalProfile, body: dict[str, Any]) -> dict[str, Any]:
    """Corpo da requisição com os padrões do perfil; o que a requisição informa prevalece."""
    if body.get("currency", profile.currency) != profile.currency:
        raise ValueError("moeda da requisição difere da do perfil; informe o câmbio")
    defaults = dict(profile.defaults)
    # tarifa e preço único são excludentes: o que a requisição informa vale no lugar de ambos
    if "tariff" in body or "electricity_price_per_kwh" in body:
        defaults.pop("tariff", None)
        defaults.pop("electricity_price_per_kwh", None)
    merged = {"currency": profile.currency, "location": profile.location, **defaults, **body}
    if profile.installation_in_adders and merged.get("installation_factor", 0) > 0:
        raise ValueError("fator de instalação duplica a instalação já incluída nos adicionais")
    return merged
