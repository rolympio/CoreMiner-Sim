"""Dados faltantes e premissas assumidas do projeto de moagem (origens A a E)."""

from coreminer.design.schema import DesignRequest

PRELIMINARY = (
    "Resultado preliminar: o índice de trabalho de Bond não foi medido (origem {origin}); a "
    "verificação de Bond (ordem de grandeza da energia) fica incerta."
)
MIN_CLASSES = 8  # abaixo disso a distribuição granulométrica da alimentação é grosseira


def completeness_report(request: DesignRequest) -> tuple[list[str], list[str]]:
    """(faltantes, premissas assumidas). Cada faltante diz a classe de necessidade e o efeito."""
    # Importação tardia: optimize importa este módulo para preencher DesignResult.
    from coreminer.design.optimize import experimental_notes

    missing: list[str] = []
    origin = request.bond_wi_kwh_t.origin
    assumed = experimental_notes(request)
    if origin != "A":
        need = "indispensável" if origin in ("D", "E") else "desejável"
        missing.append(
            f"Índice de trabalho de Bond medido em laboratório ({need}; informado com origem "
            f"{origin}): só entra na verificação de Bond e na marca de resultado preliminar; a "
            "potência do moinho vem da cinética."
        )
    if origin in ("D", "E"):
        assumed.append(PRELIMINARY.format(origin=origin))
    missing.append(
        "Parâmetros cinéticos do moinho (S e B por classe, de ensaio de laboratório) "
        "(indispensável para um projeto real): o projeto usa a cinética de exemplo (origem D); "
        "ela define a potência do moinho e o P80."
    )
    missing.append(
        "Calibração do ciclone (F1 a F4 de Plitt, de medições na planta) (desejável): o projeto "
        "usa a calibração padrão; afeta o corte, a pressão e a carga circulante."
    )
    if len(request.apertures_um) + 1 < MIN_CLASSES:
        missing.append(
            f"Distribuição granulométrica completa da alimentação (desejável): só há "
            f"{len(request.apertures_um) + 1} classes; o F80 é interpolado entre elas."
        )
    return missing, assumed
