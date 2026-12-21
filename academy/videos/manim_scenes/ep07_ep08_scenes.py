"""Cenas vetoriais Manim 0.22+ para os Episódios EP07 e EP08 da CoreMiner AI Academy.

Paleta oficial CoreMiner-Sim (web/src/tokens.css):
  - BG:      #1e2022
  - SURFACE: #282b2e
  - TEXT:    #e6e8ea
  - ACCENT:  #4c9be0
  - GOLD:    #f0c05e
  - OK:      #5bd39b
"""

from __future__ import annotations

import math

from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    UR,
    Arrow,
    Axes,
    Create,
    DashedLine,
    Dot,
    FadeIn,
    Indicate,
    Line,
    RoundedRectangle,
    Scene,
    Text,
    VGroup,
    config,
)

BG = "#1e2022"
SURFACE = "#282b2e"
BORDER = "#55595e"
TEXT = "#e6e8ea"
MUTED = "#a4abb3"
ACCENT = "#4c9be0"
GOLD = "#f0c05e"
OK = "#5bd39b"

config.background_color = BG


def make_header(step_num: str, title_str: str) -> VGroup:
    bar = RoundedRectangle(
        width=14.4,
        height=0.76,
        corner_radius=0.0,
        fill_color=SURFACE,
        fill_opacity=0.95,
        stroke_width=0,
    ).to_edge(UP, buff=0.0)
    sep = Line(LEFT * 7.2, RIGHT * 7.2, color=BORDER, stroke_width=1.5).next_to(bar, DOWN, buff=0.0)
    badge = RoundedRectangle(
        width=0.66,
        height=0.44,
        corner_radius=0.09,
        fill_color=GOLD,
        fill_opacity=1.0,
        stroke_width=0,
    ).move_to(LEFT * 6.55 + UP * 3.62)
    btxt = Text(step_num, font_size=20, weight="BOLD", color="#181a1c").move_to(badge)
    title = Text(title_str, font_size=21, weight="BOLD", color=TEXT).next_to(
        badge, RIGHT, buff=0.22
    )
    tag = Text("Manim · CoreMiner-Sim v0.4.0", font_size=15, color=MUTED).to_corner(UR, buff=0.22)
    return VGroup(bar, sep, badge, btxt, title, tag)


def make_box(
    title_str: str,
    sub_str: str,
    stroke: str,
    width: float = 3.2,
    height: float = 1.25,
) -> VGroup:
    rect = RoundedRectangle(
        width=width,
        height=height,
        corner_radius=0.14,
        fill_color=SURFACE,
        fill_opacity=1.0,
        stroke_color=stroke,
        stroke_width=2.6,
    )
    t1 = Text(title_str, font_size=16, weight="BOLD", color=stroke).move_to(
        rect.get_top() + DOWN * 0.36
    )
    t2 = Text(sub_str, font_size=13, color=TEXT, line_spacing=1.2).next_to(t1, DOWN, buff=0.14)
    return VGroup(rect, t1, t2)


class ConectoresChatGPTDeepSeekManus(Scene):
    """EP07 Ato 4: ChatGPT (OpenAPI), DeepSeek (Ollama/API) e Manus (MCP) -> CoreMiner v0.4.0."""

    def construct(self) -> None:
        self.add(make_header("04", "ChatGPT, DeepSeek e Manus no CoreMiner-Sim"))

        b1 = make_box(
            "ChatGPT",
            "Custom Actions OpenAPI\n+ MCP remoto autorizado",
            ACCENT,
            width=3.5,
            height=1.10,
        ).move_to(LEFT * 4.5 + UP * 1.85)

        b2 = make_box(
            "DeepSeek",
            "API OpenAI-compatível\nou local 100% offline (Ollama)",
            GOLD,
            width=3.5,
            height=1.10,
        ).move_to(LEFT * 4.5 + UP * 0.55)

        b3 = make_box(
            "Manus",
            "Agente autônomo + MCP\nou CLI JSON estruturada",
            OK,
            width=3.5,
            height=1.10,
        ).move_to(LEFT * 4.5 + DOWN * 0.75)

        mid = make_box(
            "Gateway Oficial",
            "OpenAPI REST (FastAPI)\nMCP JSON-RPC 2.0\nCLI JSON determinística",
            ACCENT,
            width=3.7,
            height=2.45,
        ).move_to(RIGHT * 0.3 + UP * 0.55)

        right = make_box(
            "Solver CoreMiner",
            "55 equipamentos nativos\n15 ferramentas MCP\nMesma resposta científica",
            OK,
            width=3.45,
            height=2.45,
        ).move_to(RIGHT * 4.85 + UP * 0.55)

        a1 = Arrow(b1.get_right(), mid.get_left() + UP * 0.72, buff=0.10, color=ACCENT)
        a2 = Arrow(b2.get_right(), mid.get_left(), buff=0.10, color=GOLD)
        a3 = Arrow(b3.get_right(), mid.get_left() + DOWN * 0.72, buff=0.10, color=OK)
        a4 = Arrow(mid.get_right(), right.get_left(), buff=0.10, color=OK)

        self.play(FadeIn(b1, b2, b3), run_time=1.0)
        self.play(Create(a1), Create(a2), Create(a3), FadeIn(mid), run_time=1.4)
        self.play(Create(a4), FadeIn(right), run_time=1.2)
        self.play(Indicate(mid[0], color=ACCENT), Indicate(right[0], color=OK), run_time=1.0)

        summary = RoundedRectangle(
            width=12.6,
            height=1.12,
            corner_radius=0.14,
            fill_color=SURFACE,
            fill_opacity=1.0,
            stroke_color=OK,
            stroke_width=2.2,
        ).move_to(DOWN * 2.08)
        s1 = Text(
            "Manual completo por plataforma em docs/ai/manual/plataformas/ (10 capítulos PT-BR)",
            font_size=15,
            weight="BOLD",
            color=OK,
        ).move_to(summary.get_top() + DOWN * 0.34)
        s2 = Text(
            (
                "Modelos em nuvem ou 100% offline com Ollama / LM Studio — "
                "zero dependência de fornecedor"
            ),
            font_size=14,
            color=TEXT,
        ).next_to(s1, DOWN, buff=0.15)
        self.play(FadeIn(summary, s1, s2), run_time=1.0)
        self.wait(4.5)


class CurvaParticaoPlittCalibracao(Scene):
    """EP08 Ato 4: Curva de partição de Plitt (d50c, m, Rf) calibrada + otimização no solver."""

    def construct(self) -> None:
        self.add(make_header("04", "Calibração Plitt (d50c, m, Rf) e Otimização Oficial"))

        axes = Axes(
            x_range=[1.2, 2.8, 0.4],
            y_range=[0, 1.1, 0.2],
            x_length=7.0,
            y_length=4.1,
            axis_config={"color": BORDER, "stroke_width": 2, "include_tip": False},
        ).move_to(LEFT * 2.3 + UP * 0.32)

        x_ticks = VGroup()
        for mesh in [25, 63, 125, 250, 500]:
            pt = axes.c2p(math.log10(mesh), 0)
            tick = Line(pt + DOWN * 0.08, pt + UP * 0.08, color=MUTED, stroke_width=2)
            lbl = Text(f"{mesh}", font_size=15, color=MUTED).next_to(tick, DOWN, buff=0.10)
            x_ticks.add(tick, lbl)

        y_ticks = VGroup()
        for val in [0.0, 0.2, 0.5, 0.8, 1.0]:
            pt = axes.c2p(1.2, val)
            tick = Line(pt + LEFT * 0.08, pt + RIGHT * 0.08, color=MUTED, stroke_width=2)
            lbl = Text(f"{int(val * 100)}%", font_size=15, color=MUTED).next_to(
                tick, LEFT, buff=0.10
            )
            y_ticks.add(tick, lbl)

        xlbl = Text("Tamanho de Partícula d (um, log)", font_size=16, color=TEXT).next_to(
            axes, DOWN, buff=0.42
        )
        ylbl = (
            Text("Partição ao Underflow E(d)", font_size=16, color=TEXT)
            .rotate(math.pi / 2)
            .next_to(axes, LEFT, buff=0.58)
        )
        self.play(Create(axes), FadeIn(x_ticks, y_ticks, xlbl, ylbl), run_time=1.0)

        # Curva inicial (m=1.4, d50c=160) vs curva calibrada (m=2.0, d50c=125, Rf=0.20)
        def plitt(d: float, d50c: float, m: float, rf: float) -> float:
            ec = 1.0 - math.exp(-0.693147 * (d / d50c) ** m)
            return rf + (1.0 - rf) * ec

        xs = [10 ** (1.25 + i * 0.05) for i in range(31)]
        init_pts = [axes.c2p(math.log10(d), plitt(d, 165.0, 1.35, 0.25)) for d in xs]
        cal_pts = [axes.c2p(math.log10(d), plitt(d, 125.0, 2.0, 0.20)) for d in xs]

        init_lines = VGroup(
            *[
                Line(init_pts[i], init_pts[i + 1], color=MUTED, stroke_width=2.5)
                for i in range(len(init_pts) - 1)
            ]
        )
        cal_lines = VGroup(
            *[
                Line(cal_pts[i], cal_pts[i + 1], color=OK, stroke_width=4.2)
                for i in range(len(cal_pts) - 1)
            ]
        )

        # Pontos medidos sintéticos sobre a curva calibrada
        meas_d = [32, 63, 100, 125, 180, 250, 400]
        meas_dots = VGroup(
            *[
                Dot(axes.c2p(math.log10(d), plitt(d, 125.0, 2.0, 0.20)), color=GOLD, radius=0.075)
                for d in meas_d
            ]
        )

        d50_line = DashedLine(
            axes.c2p(math.log10(125.0), 0.0),
            axes.c2p(math.log10(125.0), plitt(125.0, 125.0, 2.0, 0.20)),
            color=ACCENT,
            stroke_width=2.2,
        )
        rf_line = DashedLine(axes.c2p(1.2, 0.20), axes.c2p(2.75, 0.20), color=GOLD, stroke_width=2)

        # Painel direito com equações e parâmetros calibrados
        panel = RoundedRectangle(
            width=4.55,
            height=4.2,
            corner_radius=0.16,
            fill_color=SURFACE,
            fill_opacity=1.0,
            stroke_color=BORDER,
            stroke_width=2,
        ).move_to(RIGHT * 4.45 + UP * 0.32)

        p1 = Text("Modelo de Plitt (1976)", font_size=18, weight="BOLD", color=ACCENT).move_to(
            panel.get_top() + DOWN * 0.44
        )
        p2 = Text("E(d) = Rf + (1 - Rf) · Ec(d)", font_size=15, color=TEXT).next_to(
            p1, DOWN, buff=0.22
        )
        p3 = Text("Ec = 1 - exp(-0,693 · (d/d50c)^m)", font_size=14, color=MUTED).next_to(
            p2, DOWN, buff=0.14
        )
        p4 = Text("Parâmetros Calibrados", font_size=17, weight="BOLD", color=OK).next_to(
            p3, DOWN, buff=0.36
        )
        p5 = Text(
            (
                "• d50c = 125,0 um\n"
                "• Nitidez m = 2,00\n"
                "• Bypass Rf = 20,0%\n"
                "• R² = 1,0000 (ajuste exato)"
            ),
            font_size=15,
            color=TEXT,
            line_spacing=1.35,
        ).next_to(p4, DOWN, buff=0.18)

        self.play(
            FadeIn(panel, p1, p2, p3),
            Create(init_lines),
            FadeIn(meas_dots),
            run_time=1.4,
        )
        self.play(
            Create(cal_lines),
            Create(d50_line),
            Create(rf_line),
            FadeIn(p4, p5),
            Indicate(meas_dots, color=GOLD),
            run_time=1.8,
        )
        self.wait(4.5)
