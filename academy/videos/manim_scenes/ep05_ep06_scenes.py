"""Cenas vetoriais Manim 0.22+ para os Episódios EP05 e EP06 da CoreMiner AI Academy.

Paleta oficial CoreMiner-Sim (web/src/tokens.css):
  - BG:      #1e2022
  - SURFACE: #282b2e
  - TEXT:    #e6e8ea
  - ACCENT:  #4c9be0
  - GOLD:    #f0c05e
  - OK:      #5bd39b
"""

from __future__ import annotations

from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    UR,
    Arrow,
    Create,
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
    width: float = 3.1,
    height: float = 1.35,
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
        rect.get_top() + DOWN * 0.38
    )
    t2 = Text(sub_str, font_size=13, color=TEXT, line_spacing=1.2).next_to(t1, DOWN, buff=0.14)
    return VGroup(rect, t1, t2)


class EcossistemaMultiPlataforma(Scene):
    """EP05 Ato 4: IDEs, Codex, Antigravity e Agentes conectados ao mesmo núcleo CoreMiner."""

    def construct(self) -> None:
        self.add(make_header("04", "Camada Unificada MCP + Agent Skills"))

        left_specs = [
            ("VS Code / Cursor", ".vscode/mcp.json + Copilot", ACCENT, UP * 1.85),
            ("OpenAI Codex", "AGENTS.md + MCP stdio", GOLD, UP * 0.55),
            ("Google Antigravity", "GEMINI.md + Agent Skills", OK, DOWN * 0.75),
        ]
        left_boxes = VGroup()
        for title_s, sub_s, col, pos in left_specs:
            b = make_box(title_s, sub_s, col, width=3.4, height=1.08).move_to(LEFT * 4.55 + pos)
            left_boxes.add(b)

        mid = make_box(
            "CoreMiner MCP + Skills",
            "15 ferramentas oficiais\nAgent Skills portáveis\n20 demos reproduzíveis",
            ACCENT,
            width=3.85,
            height=2.45,
        ).move_to(RIGHT * 0.25 + UP * 0.55)

        right = make_box(
            "CoreMiner-Sim v0.4.0",
            "55 equipamentos nativos\nSolver Wegstein oficial\nParidade 0,0 um",
            OK,
            width=3.45,
            height=2.45,
        ).move_to(RIGHT * 4.85 + UP * 0.55)

        arrows_l = VGroup(
            Arrow(left_boxes[0].get_right(), mid.get_left() + UP * 0.75, buff=0.10, color=ACCENT),
            Arrow(left_boxes[1].get_right(), mid.get_left(), buff=0.10, color=GOLD),
            Arrow(left_boxes[2].get_right(), mid.get_left() + DOWN * 0.75, buff=0.10, color=OK),
        )
        arrow_r = Arrow(mid.get_right(), right.get_left(), buff=0.10, color=OK)

        self.play(FadeIn(left_boxes), run_time=1.0)
        self.play(Create(arrows_l), FadeIn(mid), run_time=1.4)
        self.play(Create(arrow_r), FadeIn(right), run_time=1.2)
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
            "Independência de fornecedor: mesma resposta científica em qualquer IDE ou agente",
            font_size=16,
            weight="BOLD",
            color=OK,
        ).move_to(summary.get_top() + DOWN * 0.34)
        s2 = Text(
            "Padrão aberto Agent Skills + MCP JSON-RPC + CLI JSON + REST OpenAPI",
            font_size=14,
            color=TEXT,
        ).next_to(s1, DOWN, buff=0.15)
        self.play(FadeIn(summary, s1, s2), run_time=1.0)
        self.wait(4.5)


class SinteseCCDS(Scene):
    """EP06 Ato 4: Síntese de Circuitos de Concentração CCDS v0.4.0 (Etapa 1 + Etapa 2)."""

    def construct(self) -> None:
        self.add(make_header("04", "Síntese de Circuitos CCDS v0.4.0: Da Meta ao Fluxograma"))

        b1 = make_box(
            "1. Especificação",
            "Fe >= 65% · SiO2 <= 6%\nP80 alvo · Bond Wi",
            GOLD,
            width=2.95,
            height=1.65,
        ).move_to(LEFT * 5.05 + UP * 0.85)

        b2 = make_box(
            "2. Moagem (Etapa 1)",
            "Dimensiona circuito\nde cominuição alvo",
            ACCENT,
            width=3.05,
            height=1.65,
        ).move_to(LEFT * 1.65 + UP * 0.85)

        b3 = make_box(
            "3. Gramática (16 regras)",
            "Magnética · Espiral\nFlotação · Remoagem",
            ACCENT,
            width=3.05,
            height=1.65,
        ).move_to(RIGHT * 1.80 + UP * 0.85)

        b4 = make_box(
            "4. Ranking Oficial",
            "Simulação Wegstein\nMelhor recuperação",
            OK,
            width=2.90,
            height=1.65,
        ).move_to(RIGHT * 5.15 + UP * 0.85)

        a1 = Arrow(b1.get_right(), b2.get_left(), buff=0.08, color=GOLD)
        a2 = Arrow(b2.get_right(), b3.get_left(), buff=0.08, color=ACCENT)
        a3 = Arrow(b3.get_right(), b4.get_left(), buff=0.08, color=OK)

        self.play(FadeIn(b1), run_time=0.8)
        self.play(Create(a1), FadeIn(b2), run_time=1.0)
        self.play(Create(a2), FadeIn(b3), run_time=1.0)
        self.play(Create(a3), FadeIn(b4), run_time=1.0)
        self.play(Indicate(b3[0], color=ACCENT), Indicate(b4[0], color=OK), run_time=1.0)

        summary = RoundedRectangle(
            width=12.6,
            height=1.25,
            corner_radius=0.14,
            fill_color=SURFACE,
            fill_opacity=1.0,
            stroke_color=OK,
            stroke_width=2.2,
        ).move_to(DOWN * 1.92)
        s1 = Text(
            (
                "Disponível na Web UI v0.4.0 (Circuit Design & Optimization) "
                "e via MCP synthesize_circuit"
            ),
            font_size=15,
            weight="BOLD",
            color=OK,
        ).move_to(summary.get_top() + DOWN * 0.36)
        s2 = Text(
            (
                "Cada candidato é simulado integralmente no solver oficial "
                "com rastreabilidade completa"
            ),
            font_size=14,
            color=TEXT,
        ).next_to(s1, DOWN, buff=0.18)
        self.play(FadeIn(summary, s1, s2), run_time=1.0)
        self.wait(4.5)
