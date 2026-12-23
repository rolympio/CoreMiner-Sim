"""Planilha de engenharia (XLSX, sem macros, com fórmulas). Subconjunto das abas do escopo:
00, 03, 13, 16, 22, 34, 38 e 39. As demais dependem de módulos ainda não implementados."""

from datetime import date
from importlib.metadata import version
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from coreminer.plant.parametric import BASE_INDEX_MS_1989, CAMM_MILLS, SOURCE, ST_PER_T
from coreminer.plant.prompt_master import PROMPT_MASTER
from coreminer.plant.study import PlantStudy

INPUT = PatternFill("solid", fgColor="FFF2CC")  # entrada / campo autorizado para atualização
CALC = PatternFill("solid", fgColor="E2EFDA")  # calculado: preservar a fórmula
BOLD = Font(bold=True)

# Colunas da aba 16 (ordem fixa; o dicionário de dados da aba 39 as descreve).
CAPEX_COLS = (
    "ID do item", "Tag", "Quantidade", "Preço original", "Moeda", "Data-base original",
    "Nível (hierarquia)", "Fonte original", "Preço atualizado", "Nova fonte",
    "Data da atualização", "Método", "Confiança", "Justificativa", "Preço vigente",
    "Variação %", "Aquisição", "Instalação", "Total",
)  # fmt: skip
UPDATABLE = ("I", "J", "K", "L", "M", "N")  # só estas colunas da aba 16 podem ser atualizadas


def _header(ws: Worksheet, row: int, titles: tuple[str, ...]) -> None:
    for c, t in enumerate(titles, 1):
        ws.cell(row, c, t).font = BOLD


def prompt_text(study: PlantStudy | None = None) -> str:
    """Prompt Master + bloco de contexto do estudo (para TXT/Markdown)."""
    if study is None:
        return PROMPT_MASTER
    r = study.request
    ctx = (
        f"\n---\n## Contexto do estudo\n- Projeto: {r.study_name}\n"
        f"- Localização cadastrada: {r.location or 'não informada (solicitar confirmação)'}\n"
        f"- Moeda: {r.currency}\n- CoreMiner-Sim: {version('coreminer')}\n"
    )
    return PROMPT_MASTER + ctx


def build_xlsx(study: PlantStudy) -> bytes:
    r = study.request
    wb = Workbook()
    cap = wb.active
    if cap is None:
        raise RuntimeError("planilha sem aba ativa")
    cap.title = "00 Capa"
    meta = [
        ("Estudo", r.study_name),
        ("Localização cadastrada", r.location or "não informada"),
        ("Moeda", r.currency),
        ("Versão do CoreMiner-Sim", version("coreminer")),
        ("Data de geração", date.today().isoformat()),
        ("Aviso", "Estimativa conceitual; não é orçamento, cotação nem estudo de viabilidade."),
    ]
    for i, (k, mv) in enumerate(meta, 1):
        cap.cell(i, 1, k).font = BOLD
        cap.cell(i, 2, mv)

    # 03 — critérios: células de entrada referenciadas pelas fórmulas das outras abas
    crit = wb.create_sheet("03 Critérios de projeto")
    c = r.criteria
    rows = [
        ("Capacidade nominal (t/h, sólidos secos)", c.nominal_tph.value, INPUT),
        ("Horas efetivas por ano (h)", c.effective_hours, INPUT),
        ("Alimentação anual (t)", "=B1*B2", CALC),
        ("Fator de projeto (só dimensionamento)", c.design_factor, INPUT),
        ("Capacidade de projeto (t/h)", "=B1*B4", CALC),
        ("Eficiência do acionamento (hipótese, origem D)", r.drive_efficiency, INPUT),
        ("Fator de instalação (hipótese do usuário)", r.installation_factor, INPUT),
        ("Preço da energia (moeda/kWh)", r.electricity_price_per_kwh, INPUT),
    ]
    for i, (k, v, fill) in enumerate(rows, 1):
        crit.cell(i, 1, k)
        cell = crit.cell(i, 2, v)
        cell.fill = fill
    crit_ref = "'03 Critérios de projeto'!"

    ds = wb.create_sheet("10 Dimensionamento")
    _header(ds, 1, ("Tag", "Tipo", "Função", "Vazão total (t/h)", "Unid. operando", "Reserva",
                    "Capacidade unitária (t/h)", "Potência por unidade (kW)", "kWh/t", "Equação",
                    "Fonte", "Limitações", "Modelos comerciais",
                    "Confirmar com fabricante"))  # fmt: skip
    for i, sh in enumerate(study.sheets, 2):
        for col, val in enumerate(
            (sh.tag, sh.kind, sh.function, sh.design_tph_total, sh.operating_units,
             sh.standby_units, sh.unit_capacity_tph, sh.absorbed_kw_per_unit,
             sh.specific_energy_kwh_t, sh.model_equation, sh.source, "; ".join(sh.limitations),
             ", ".join(sh.commercial_models) or "nenhum consultado",
             "sim" if sh.needs_vendor_confirmation else "não"), 1,
        ):  # fmt: skip
            ds.cell(i, col, val)

    en = wb.create_sheet("13 Consumo energético")
    _header(en, 1, ("Tag", "Área", "Potência absorvida (kW)", "Eficiência", "Elétrica (kW)",
                    "Horas/ano", "kWh/ano", "kWh/t alimentada"))  # fmt: skip
    for i, it in enumerate(study.energy.items, 2):
        absorbed = it.electrical_kw * r.drive_efficiency
        en.cell(i, 1, it.tag)
        en.cell(i, 2, it.area)
        en.cell(i, 3, absorbed).fill = INPUT
        en.cell(i, 4, f"={crit_ref}B6")
        en.cell(i, 5, f"=C{i}/D{i}").fill = CALC
        en.cell(i, 6, f"={crit_ref}B2")
        en.cell(i, 7, f"=E{i}*F{i}").fill = CALC
        en.cell(i, 8, f"=G{i}/{crit_ref}B3").fill = CALC
    last = len(study.energy.items) + 1
    tot = last + 1
    en.cell(tot, 1, "Total").font = BOLD
    en.cell(tot, 7, f"=SUM(G2:G{last})").fill = CALC
    en.cell(tot, 8, f"=G{tot}/{crit_ref}B3").fill = CALC
    if study.missing_power:
        en.cell(
            tot + 2,
            1,
            "Sem potência publicada pelo modelo (informar): " + ", ".join(study.missing_power),
        )

    cx = wb.create_sheet("16 CAPEX equipamentos")
    _header(cx, 1, CAPEX_COLS)
    prices = {p.tag: p for p in r.prices}
    for i, ln in enumerate(study.capex, 2):
        p = prices[ln.tag]
        vals: tuple[str | float, ...] = (
            ln.item_id, ln.tag, ln.quantity, p.unit_price, p.currency, p.base_date,
            p.level, p.source,
        )  # fmt: skip
        for col, val in enumerate(vals, 1):
            cx.cell(i, col, val)
        for letter in UPDATABLE:
            cx[f"{letter}{i}"].fill = INPUT
        cx[f"O{i}"] = f'=IF(I{i}="",D{i},I{i})'
        cx[f"P{i}"] = f'=IF(I{i}="","",I{i}/D{i}-1)'
        cx[f"Q{i}"] = f"=C{i}*O{i}"
        cx[f"R{i}"] = f"=Q{i}*{crit_ref}B7"
        cx[f"S{i}"] = f"=Q{i}+R{i}"
        for letter in "OPQRS":
            cx[f"{letter}{i}"].fill = CALC
    cl = len(study.capex) + 1
    cx.cell(cl + 1, 1, "Total").font = BOLD
    cx[f"S{cl + 1}"] = f"=SUM(S2:S{max(cl, 2)})"
    if study.missing_prices:
        cx.cell(cl + 3, 1, "Itens que necessitam de cotação: " + ", ".join(study.missing_prices))

    if study.benchmark is not None:
        m = CAMM_MILLS[study.benchmark.model]
        bm = wb.create_sheet("21 Benchmark paramétrico")
        bm_rows: list[tuple[str, Any, PatternFill | None]] = [
            ("Modelo (Camm, 1991)", m.name, None),
            ("Capacidade de projeto (st/d)", f"={crit_ref}B5*24*{ST_PER_T!r}", CALC),
            ("Faixa de validade mín (st/d)", m.min_st_d, None),
            ("Faixa de validade máx (st/d)", m.max_st_d, None),
            ("Capital: A", m.capital_a, INPUT),
            ("Capital: B", m.capital_b, INPUT),
            ("OPEX: A (US$/st)", m.opex_a, INPUT),
            ("OPEX: B", m.opex_b, INPUT),
            ("Índice-base (M&S 1989)", BASE_INDEX_MS_1989, INPUT),
            ("Índice da data-alvo (informado)", study.request.benchmark_index, INPUT),
            ("Capital em US$ de 1989", "=B5*B2^B6", CALC),
            ("Fator de atualização", "=B10/B9", CALC),
            ("Capital atualizado (US$)", "=B11*B12", CALC),
            ("OPEX em US$/st de 1989", "=B7*B2^B8", CALC),
            ("OPEX atualizado (US$/st)", "=B14*B12", CALC),
            ("OPEX anual atualizado (US$)", f"=B15*{crit_ref}B3*{ST_PER_T!r}", CALC),
            ("Verificação da faixa", '=IF(AND(B2>=B3,B2<=B4),"dentro","FORA DA FAIXA")', CALC),
        ]
        for i, (k, v, bfill) in enumerate(bm_rows, 1):
            bm.cell(i, 1, k)
            cell = bm.cell(i, 2, v)
            if bfill is not None:
                cell.fill = bfill
        bm.cell(19, 1, "Fonte: " + SOURCE)
        bm.cell(
            20,
            1,
            "USD, dólares de 1989 atualizados por índice; sem câmbio. Inclui capital de giro.",
        )
        bm.cell(21, 1, "Benchmark de ordem de grandeza (nível 4); não somar ao CAPEX da aba 16.")

    ox = wb.create_sheet("22 OPEX energia")
    ox["A1"], ox["B1"] = "Energia anual (kWh)", f"='13 Consumo energético'!G{tot}"
    ox["A2"], ox["B2"] = "Preço (moeda/kWh)", f"={crit_ref}B8"
    ox["A3"], ox["B3"] = "Custo anual de energia", '=IF(B2="","preço não informado",B1*B2)'
    ox["A4"], ox["B4"] = "Custo por t alimentada", f'=IF(B2="","",B3/{crit_ref}B3)'
    if r.tariff is not None:
        t = r.tariff
        tf = wb.create_sheet("14 Tarifas de energia")
        trows: list[tuple[str, Any]] = [
            ("Energia ponta (moeda/kWh)", t.energy_peak_per_kwh),
            ("Energia fora de ponta (moeda/kWh)", t.energy_offpeak_per_kwh),
            ("Demanda ponta (moeda/kW·mês)", t.demand_peak_per_kw_month),
            ("Demanda fora de ponta (moeda/kW·mês)", t.demand_offpeak_per_kw_month),
            ("Fração dos kWh na ponta", t.peak_share_of_energy),
            ("Tributos (por dentro)", t.tax_rate),
            ("Demanda ponta (kW)", t.contracted_demand_peak_kw
             or f"=SUM('13 Consumo energético'!E2:E{last})"),
            ("Demanda fora de ponta (kW)", t.contracted_demand_offpeak_kw
             or f"=SUM('13 Consumo energético'!E2:E{last})"),
            ("Fonte", t.source),
            ("Data-base", t.base_date),
        ]  # fmt: skip
        for i, (k, v) in enumerate(trows, 1):
            tf.cell(i, 1, k)
            tf.cell(i, 2, v).fill = INPUT
        ox["A3"] = "Custo anual de energia (tarifa da aba 14)"
        ox["B3"] = (
            "=(B1*(B5_*B1_+(1-B5_)*B2_)+12*(B7_*B3_+B8_*B4_))/(1-B6_)".replace(
                "B1_", "'14 Tarifas de energia'!B1"
            )
            .replace("B2_", "'14 Tarifas de energia'!B2")
            .replace("B3_", "'14 Tarifas de energia'!B3")
            .replace("B4_", "'14 Tarifas de energia'!B4")
            .replace("B5_", "'14 Tarifas de energia'!B5")
            .replace("B6_", "'14 Tarifas de energia'!B6")
            .replace("B7_", "'14 Tarifas de energia'!B7")
            .replace("B8_", "'14 Tarifas de energia'!B8")
        )
        ox["A2"], ox["B2"] = "Preço único", "não usado (tarifa na aba 14)"
        ox["B4"] = f"=B3/{crit_ref}B3"
    for a in ("B1", "B3", "B4"):
        ox[a].fill = CALC

    if r.personnel:
        pe = wb.create_sheet("23 OPEX pessoal")
        _header(pe, 1, ("Cargo", "Postos", "Pessoas/posto", "Efetivo", "Salário mensal",
                        "Meses pagos/ano", "Encargos", "Benefícios mensais", "Custo anual",
                        "Fonte", "Data-base"))  # fmt: skip
        for row, pos in enumerate(r.personnel, 2):
            pe.append((
                pos.role, pos.posts, pos.staff_per_post, f"=B{row}*C{row}", pos.monthly_salary,
                pos.months_paid_per_year, pos.charges_rate, pos.monthly_benefits,
                f"=D{row}*(E{row}*F{row}*(1+G{row})+H{row}*12)", pos.source, pos.base_date,
            ))  # fmt: skip
            for letter in "BCEFGH":
                pe[f"{letter}{row}"].fill = INPUT
            pe[f"D{row}"].fill = pe[f"I{row}"].fill = CALC
        last_row = len(r.personnel) + 1
        pe.cell(last_row + 1, 1, "Total anual")
        pe.cell(last_row + 1, 9, f"=SUM(I2:I{last_row})").fill = CALC
        pe.cell(last_row + 2, 1, "Custo por t alimentada")
        pe.cell(last_row + 2, 9, f"=I{last_row + 1}/{crit_ref}B3").fill = CALC

    if r.capex_adders:
        ca = wb.create_sheet("17 CAPEX adicionais")
        _header(ca, 1, ("Item", "Categoria", "Base", "Valor", "Nível de preço", "Custo",
                        "Fonte", "Data-base"))  # fmt: skip
        eq_total = f"'16 CAPEX equipamentos'!S{cl + 1}"
        for arow, adder in enumerate(r.capex_adders, 2):
            base_f = {
                "fixo": "1",
                "pct_equipamentos": eq_total,
                "pct_subtotal": f"({eq_total}+SUM(F$1:F{arow - 1}))",
            }[adder.basis]
            ca.append((
                adder.name, adder.category, adder.basis, adder.amount, adder.level,
                f"=D{arow}*{base_f}", adder.source, adder.base_date,
            ))  # fmt: skip
            ca[f"D{arow}"].fill = INPUT
            ca[f"F{arow}"].fill = CALC
        add_last = len(r.capex_adders) + 1
        ca.cell(add_last + 1, 1, "Total adicionais")
        ca.cell(add_last + 1, 6, f"=SUM(F2:F{add_last})").fill = CALC
        ca.cell(add_last + 2, 1, "CAPEX total (equipamentos + adicionais)")
        ca.cell(add_last + 2, 6, f"={eq_total}+F{add_last + 1}").fill = CALC

    if r.capex_uncertainty is not None:
        u = r.capex_uncertainty
        un = wb.create_sheet("25 Incerteza CAPEX")
        eq_ref = f"'16 CAPEX equipamentos'!S{cl + 1}"
        total_ref = (
            f"'17 CAPEX adicionais'!F{len(r.capex_adders) + 3}" if r.capex_adders else eq_ref
        )
        unc_rows: list[tuple[str, Any]] = [
            ("Classe de estimativa (AACE)", u.aace_class),
            ("Limite inferior (fração)", u.low_fraction),
            ("Limite superior (fração)", u.high_fraction),
            ("Fonte da faixa", u.source),
            ("CAPEX estimado", f"={total_ref}"),
            ("CAPEX mínimo", "=B5*(1+B2)"),
            ("CAPEX máximo", "=B5*(1+B3)"),
        ]
        for urow, (label, val) in enumerate(unc_rows, 1):
            un.cell(urow, 1, label)
            un.cell(urow, 2, val).fill = INPUT if urow <= 4 else CALC

    if r.opex_items:
        ot = wb.create_sheet("24 OPEX insumos e manutenção")
        _header(ot, 1, ("Item", "Categoria", "Base", "Valor", "Nível de preço", "Custo anual",
                        "Fonte", "Data-base"))  # fmt: skip
        base_ref = {
            "por_t_alimentada": f"{crit_ref}B3",
            "por_ano": "1",
            "pct_capex_ano": f"'16 CAPEX equipamentos'!S{cl + 1}",
        }
        for orow, oitem in enumerate(r.opex_items, 2):
            ot.append((
                oitem.name, oitem.category, oitem.basis, oitem.amount, oitem.level,
                f"=D{orow}*{base_ref[oitem.basis]}", oitem.source, oitem.base_date,
            ))  # fmt: skip
            ot[f"D{orow}"].fill = INPUT
            ot[f"F{orow}"].fill = CALC
        opex_last = len(r.opex_items) + 1
        ot.cell(opex_last + 1, 1, "Total anual")
        ot.cell(opex_last + 1, 6, f"=SUM(F2:F{opex_last})").fill = CALC
        ot.cell(opex_last + 2, 1, "Custo por t alimentada")
        ot.cell(opex_last + 2, 6, f"=F{opex_last + 1}/{crit_ref}B3").fill = CALC

    mem = wb.create_sheet("35 Memória de cálculo")
    _header(mem, 1, ("Grandeza", "Como foi calculada", "Valor", "Unidade"))
    c = study.request.criteria
    memory: list[tuple[str, str, Any, str]] = [
        ("Alimentação anual", "vazão nominal × horas efetivas", c.annual_feed_t, "t/ano"),
        ("Horas efetivas", "informadas, ou horas programadas × disponibilidade × utilização",
         c.effective_hours, "h/ano"),
        ("Vazão de projeto", "vazão nominal × fator de projeto (não altera a produção)",
         c.design_tph, "t/h"),
        ("Energia anual", "Σ potência absorvida ÷ eficiência × horas efetivas (reserva fora)",
         study.energy.annual_kwh, "kWh/ano"),
        ("Demanda simultânea", "Σ potência elétrica dos equipamentos em operação",
         study.energy.simultaneous_demand_kw, "kW"),
        ("CAPEX de equipamentos", "Σ quantidade × preço × (1 + fator de instalação)",
         study.capex_total, r.currency),
        ("CAPEX adicional", "itens fixos ou percentuais, aplicados na ordem informada",
         study.capex_adders_total, r.currency),
        ("OPEX de energia", "preço único × kWh, ou tarifa com demanda e tributos por dentro",
         study.energy_cost_annual, f"{r.currency}/ano"),
        ("OPEX de pessoal", "Σ efetivo × (salário × meses × (1+encargos) + benefícios × 12)",
         study.personnel_cost_annual, f"{r.currency}/ano"),
        ("OPEX de insumos e manutenção", "por t alimentada, fixo, ou fração do CAPEX de equip.",
         study.opex_items_annual, f"{r.currency}/ano"),
    ]  # fmt: skip
    for entry in memory:
        mem.append(entry)

    pr = wb.create_sheet("34 Premissas e exclusões")
    for i, n in enumerate(study.notes, 1):
        pr.cell(i, 1, n)

    hist = wb.create_sheet("38 Histórico")
    _header(hist, 1, ("Versão", "Data", "Descrição", "Responsável"))
    hist.append(
        ("v1", date.today().isoformat(), "Geração original pelo CoreMiner-Sim", "CoreMiner-Sim")
    )

    ia = wb.create_sheet("39 Atualizar custos com IA")
    ia["A1"] = "Instruções: anexe esta planilha à IA e envie o prompt abaixo."
    ia["A1"].font = BOLD
    ia["A2"] = (
        f"Projeto: {r.study_name} | Local: {r.location or 'não informado'} | Moeda: {r.currency}"
    )
    ia["A3"] = f"CoreMiner-Sim {version('coreminer')} | Gerada em {date.today().isoformat()}"
    ia["A4"] = "Células autorizadas (fundo amarelo): aba 16, colunas " + ", ".join(UPDATABLE)
    ia["A5"] = "Fórmulas a preservar (fundo verde): todas as abas; nunca sobrescrever com valores."
    ia["A6"] = "Preço original (aba 16, coluna D) nunca é apagado; o preço vigente é a coluna O."
    ia["A8"] = "DICIONÁRIO DE DADOS (aba 16)"
    ia["A8"].font = BOLD
    row = 9
    for col_letter, title in zip("ABCDEFGHIJKLMNOPQRS", CAPEX_COLS, strict=True):
        kind = "atualizável" if col_letter in UPDATABLE else "não alterar"
        ia.cell(row, 1, f"{col_letter}: {title} ({kind})")
        row += 1
    row += 1
    ia.cell(row, 1, "PROMPT MASTER").font = BOLD
    for line in PROMPT_MASTER.splitlines():
        row += 1
        ia.cell(row, 1, line)
    ia.column_dimensions["A"].width = 120

    for ws in wb.worksheets[1:]:
        ws.column_dimensions["A"].width = max(ws.column_dimensions["A"].width or 0, 40)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
