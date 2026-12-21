"""Cenas vetoriais Manim 0.22+ para os Episódios EP03 e EP04 da CoreMiner AI Academy.

Paleta oficial CoreMiner-Sim (web/src/tokens.css):
  - BG:      #1e2022
  - SURFACE: #282b2e
  - TEXT:    #e6e8ea
  - ACCENT:  #4c9be0
  - GOLD:    #f0c05e
  - DANGER:  #ff6b6b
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
DANGER = "#ff6b6b"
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
    width: float = 3.25,
    height: float = 1.45,
) -> VGroup:
    rect = RoundedRectangle(
        width=width,
        height=height,
        corner_radius=0.14,
        fill_color=SURFACE,
        fill_opacity=1.0,
        stroke_color=stroke,
        stroke_width=2.8,
    )
    t1 = Text(title_str, font_size=17, weight="BOLD", color=stroke).move_to(
        rect.get_top() + DOWN * 0.42
    )
    t2 = Text(sub_str, font_size=13, color=TEXT, line_spacing=1.2).next_to(t1, DOWN, buff=0.16)
    return VGroup(rect, t1, t2)


class ArquiteturaMCPPrivada(Scene):
    """EP03 Ato 4: Fluxo MCP stdio 100% local (Claude Code / OpenCode -> Solver Oficial)."""

    def construct(self) -> None:
        self.add(make_header("04", "Arquitetura MCP Local: Claude Code, OpenCode e Solver"))

        b_claude = make_box(
            "Claude Code",
            "CLI + MCP stdio\nclaude mcp add coreminer",
            ACCENT,
            width=3.2,
            height=1.35,
        ).move_to(LEFT * 4.7 + UP * 1.45)

        b_oc = make_box(
            "OpenCode / Locais",
            "opencode.json + Ollama\n100% offline na estação",
            GOLD,
            width=3.2,
            height=1.35,
        ).move_to(LEFT * 4.7 + DOWN * 0.35)

        b_mcp = make_box(
            "CoreMiner MCP Server",
            (
                "JSON-RPC 2.0 (stdio / HTTP)\n"
                "15 ferramentas oficiais\n"
                "user_models bloqueado no serviço"
            ),
            OK,
            width=4.20,
            height=2.25,
        ).move_to(RIGHT * 0.1 + UP * 0.55)

        b_solver = make_box(
            "Solver Wegstein",
            "55 equipamentos nativos\nSíntese CCDS v0.4.0\nResíduo 2,21e-9 t/h",
            ACCENT,
            width=3.25,
            height=2.25,
        ).move_to(RIGHT * 4.95 + UP * 0.55)

        a1 = Arrow(b_claude.get_right(), b_mcp.get_left() + UP * 0.45, buff=0.10, color=ACCENT)
        a2 = Arrow(b_oc.get_right(), b_mcp.get_left() + DOWN * 0.45, buff=0.10, color=GOLD)
        a3 = Arrow(b_mcp.get_right(), b_solver.get_left(), buff=0.10, color=OK)

        self.play(FadeIn(b_claude, b_oc), run_time=1.0)
        self.play(Create(a1), Create(a2), FadeIn(b_mcp), run_time=1.4)
        self.play(Create(a3), FadeIn(b_solver), run_time=1.4)
        self.play(Indicate(b_mcp[0], color=OK), Indicate(b_solver[0], color=ACCENT), run_time=1.0)

        # Cartão de garantias centralizado acima da faixa de legendas
        summary = RoundedRectangle(
            width=12.6,
            height=1.22,
            corner_radius=0.14,
            fill_color=SURFACE,
            fill_opacity=1.0,
            stroke_color=OK,
            stroke_width=2.2,
        ).move_to(DOWN * 1.98)
        s1 = Text(
            "Paridade Comprovada: MCP stdio == HTTP (0,0 um)  |  12 iterações  |  P80 = 106,67 um",
            font_size=16,
            weight="BOLD",
            color=OK,
        ).move_to(summary.get_top() + DOWN * 0.36)
        s2 = Text(
            "Privacidade total: dados de planta permanecem na estação · "
            "código de usuário bloqueado no serviço",
            font_size=14,
            color=TEXT,
        ).next_to(s1, DOWN, buff=0.18)
        self.play(FadeIn(summary, s1, s2), run_time=1.1)
        self.wait(4.5)


class PipelineExcelCopilot(Scene):
    """EP04 Ato 4: Pipeline corporativo seguro Excel + Microsoft 365 Copilot -> CoreMiner v0.4.0."""

    def construct(self) -> None:
        self.add(make_header("04", "Pipeline Corporativo: Excel, Copilot 365 e CoreMiner"))

        b1 = make_box(
            "1. Planilha (.xlsx)",
            "Abas reais, unidades mm/um\nOriginal nunca é alterado",
            GOLD,
            width=2.95,
            height=1.65,
        ).move_to(LEFT * 5.05 + UP * 0.85)

        b2 = make_box(
            "2. Excel / Copilot",
            "Office.js + Declarative Agent\nConfirmação humana",
            ACCENT,
            width=3.05,
            height=1.65,
        ).move_to(LEFT * 1.65 + UP * 0.85)

        b3 = make_box(
            "3. Proxy HTTPS",
            "Validação Host e Origin\nBloqueia Prompt Injection",
            DANGER,
            width=2.95,
            height=1.65,
        ).move_to(RIGHT * 1.75 + UP * 0.85)

        b4 = make_box(
            "4. Solver Oficial",
            "CoreMiner-Sim v0.4.0\nNova aba auditável",
            OK,
            width=2.95,
            height=1.65,
        ).move_to(RIGHT * 5.10 + UP * 0.85)

        a1 = Arrow(b1.get_right(), b2.get_left(), buff=0.08, color=GOLD)
        a2 = Arrow(b2.get_right(), b3.get_left(), buff=0.08, color=ACCENT)
        a3 = Arrow(b3.get_right(), b4.get_left(), buff=0.08, color=OK)

        self.play(FadeIn(b1), run_time=0.8)
        self.play(Create(a1), FadeIn(b2), run_time=1.0)
        self.play(Create(a2), FadeIn(b3), run_time=1.0)
        self.play(Create(a3), FadeIn(b4), run_time=1.0)
        self.play(Indicate(b3[0], color=DANGER), Indicate(b4[0], color=OK), run_time=1.0)

        # Cartão de resumo técnico acima das legendas
        summary = RoundedRectangle(
            width=12.6,
            height=1.30,
            corner_radius=0.14,
            fill_color=SURFACE,
            fill_opacity=1.0,
            stroke_color=ACCENT,
            stroke_width=2.2,
        ).move_to(DOWN * 1.88)
        s1 = Text(
            "Zero equações em JavaScript · 5 operações OpenAPI · "
            "Manifestos M365 validados contra schemas oficiais",
            font_size=15,
            weight="BOLD",
            color=OK,
        ).move_to(summary.get_top() + DOWN * 0.38)
        s2 = Text(
            "Proteção ativa contra Formula Injection, CSV Injection e Prompt Injection · "
            "Exportação rastreável",
            font_size=14,
            color=TEXT,
        ).next_to(s1, DOWN, buff=0.18)
        self.play(FadeIn(summary, s1, s2), run_time=1.1)
        self.wait(4.5)
