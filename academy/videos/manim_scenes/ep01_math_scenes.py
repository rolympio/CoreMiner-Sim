"""Cenas vetoriais Manim 0.22+ para o Episódio Piloto EP01 do CoreMiner AI Integration.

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
    CurvedArrow,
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
    tag = Text("Manim · CoreMiner-Sim", font_size=15, color=MUTED).to_corner(UR, buff=0.22)
    return VGroup(bar, sep, badge, btxt, title, tag)


class CurvaGranulometricaP80(Scene):
    """Ato 3: Curva PSD logarítmica real (206,94 -> 106,67 um) e rejeição NON_MONOTONIC_PASSING."""

    def construct(self) -> None:
        header = make_header("03", "Curva Granulométrica (SizeGrid) e Bloqueio Físico")
        self.add(header)

        # Zona superior/central (deixa a faixa inferior livre para legendas)
        axes = Axes(
            x_range=[1.3, 2.8, 0.3],
            y_range=[0, 110, 20],
            x_length=7.3,
            y_length=4.2,
            axis_config={"color": BORDER, "stroke_width": 2, "include_tip": False},
        ).move_to(LEFT * 2.25 + UP * 0.32)

        x_ticks = VGroup()
        for mesh in [32, 63, 125, 250, 500]:
            lx = math.log10(mesh)
            pt = axes.c2p(lx, 0)
            tick = Line(pt + DOWN * 0.08, pt + UP * 0.08, color=MUTED, stroke_width=2)
            lbl = Text(f"{mesh}", font_size=16, color=MUTED).next_to(tick, DOWN, buff=0.10)
            x_ticks.add(tick, lbl)

        y_ticks = VGroup()
        for pct in [0, 20, 40, 60, 80, 100]:
            pt = axes.c2p(1.3, pct)
            tick = Line(pt + LEFT * 0.08, pt + RIGHT * 0.08, color=MUTED, stroke_width=2)
            lbl = Text(f"{pct}%", font_size=16, color=MUTED).next_to(tick, LEFT, buff=0.10)
            y_ticks.add(tick, lbl)

        x_label = Text("Abertura da Malha (um, escala log)", font_size=17, color=TEXT).next_to(
            axes, DOWN, buff=0.45
        )
        y_label = (
            Text("Passante (%)", font_size=17, color=TEXT)
            .rotate(math.pi / 2)
            .next_to(axes, LEFT, buff=0.62)
        )

        self.play(Create(axes), FadeIn(x_ticks, y_ticks, x_label, y_label), run_time=1.0)

        # Linha horizontal de 80% passante (rótulo limpo dentro do gráfico)
        line80 = DashedLine(axes.c2p(1.3, 80), axes.c2p(2.78, 80), color=GOLD, stroke_width=2)
        lbl80 = Text("P80 (80%)", font_size=16, weight="BOLD", color=GOLD).move_to(
            axes.c2p(1.52, 86)
        )
        self.play(Create(line80), FadeIn(lbl80), run_time=0.7)

        # Curva real Feed (Auditoria 002): P80 = 206.94 um
        feed_pts = [(32, 18), (63, 40), (125, 64), (250, 86), (500, 100)]
        feed_coords = [axes.c2p(math.log10(m), p) for m, p in feed_pts]
        feed_lines = VGroup(
            *[
                Line(feed_coords[i], feed_coords[i + 1], color=ACCENT, stroke_width=4)
                for i in range(len(feed_coords) - 1)
            ]
        )
        feed_dots = VGroup(*[Dot(c, color=ACCENT, radius=0.07) for c in feed_coords])
        feed_p80 = DashedLine(
            axes.c2p(math.log10(206.94), 80),
            axes.c2p(math.log10(206.94), 0),
            color=ACCENT,
            stroke_width=2,
        )

        # Curva produto Overflow circuito oficial (P80 = 106.67 um)
        ov_pts = [(32, 34), (63, 59), (106.67, 80), (125, 86), (250, 97), (500, 100)]
        ov_coords = [axes.c2p(math.log10(m), p) for m, p in ov_pts]
        ov_lines = VGroup(
            *[
                Line(ov_coords[i], ov_coords[i + 1], color=OK, stroke_width=4)
                for i in range(len(ov_coords) - 1)
            ]
        )
        ov_dots = VGroup(*[Dot(c, color=OK, radius=0.065) for c in ov_coords])
        ov_p80 = DashedLine(
            axes.c2p(math.log10(106.67), 80),
            axes.c2p(math.log10(106.67), 0),
            color=OK,
            stroke_width=2,
        )

        # Painel direito bem enquadrado acima da faixa de legenda
        panel = RoundedRectangle(
            width=4.55,
            height=4.45,
            corner_radius=0.16,
            fill_color=SURFACE,
            fill_opacity=1.0,
            stroke_color=BORDER,
            stroke_width=2,
        ).move_to(RIGHT * 4.45 + UP * 0.32)

        card1_t = Text("Alimentação (Feed)", font_size=19, weight="BOLD", color=ACCENT).move_to(
            panel.get_top() + DOWN * 0.45
        )
        card1_v = Text("P80 = 206,94 um  (78,0 t/h)", font_size=17, color=TEXT).next_to(
            card1_t, DOWN, buff=0.12
        )

        card2_t = Text("Produto (Overflow)", font_size=19, weight="BOLD", color=OK).next_to(
            card1_v, DOWN, buff=0.34
        )
        card2_v = Text("P80 = 106,67 um  (oficial)", font_size=17, color=TEXT).next_to(
            card2_t, DOWN, buff=0.12
        )

        self.play(
            FadeIn(panel),
            Create(feed_lines),
            FadeIn(feed_dots, card1_t, card1_v),
            Create(feed_p80),
            run_time=1.8,
        )
        self.play(Create(ov_lines), FadeIn(ov_dots, card2_t, card2_v), Create(ov_p80), run_time=1.8)

        # Erro físico Auditoria 002: Underflow 48% em 125 um -> 55% em 63 um
        bad_a = axes.c2p(math.log10(125), 48)
        bad_b = axes.c2p(math.log10(63), 55)
        bad_seg = Line(bad_a, bad_b, color=DANGER, stroke_width=5)
        bad_dots = VGroup(
            Dot(bad_a, color=DANGER, radius=0.09), Dot(bad_b, color=DANGER, radius=0.09)
        )

        rej_box = RoundedRectangle(
            width=4.1,
            height=1.42,
            corner_radius=0.14,
            fill_color="#3b2325",
            fill_opacity=1.0,
            stroke_color=DANGER,
            stroke_width=2.5,
        ).move_to(panel.get_bottom() + UP * 0.92)
        rej_t1 = Text("REJEITADO PELO SOLVER", font_size=16, weight="BOLD", color=DANGER).move_to(
            rej_box.get_top() + DOWN * 0.32
        )
        rej_t2 = Text("NON_MONOTONIC_PASSING", font_size=15, weight="BOLD", color=GOLD).next_to(
            rej_t1, DOWN, buff=0.12
        )
        rej_t3 = Text("125 um: 48% -> 63 um: 55%", font_size=15, color=TEXT).next_to(
            rej_t2, DOWN, buff=0.10
        )

        self.play(Create(bad_seg), FadeIn(bad_dots), run_time=1.0)
        self.play(
            FadeIn(rej_box, rej_t1, rej_t2, rej_t3), Indicate(bad_dots, color=DANGER), run_time=1.2
        )
        self.wait(4.5)


class ConvergenciaWegstein(Scene):
    """Ato 4: Circuito fechado de moagem e curva de resíduo do método de Wegstein (12 iterações)."""

    def construct(self) -> None:
        header = make_header("04", "Circuito Fechado com Reciclo e Convergência Wegstein")
        self.add(header)

        # ---- Esquerda: Fluxograma bem espaçado sem colidir com o gráfico da direita ----
        mill = RoundedRectangle(
            width=2.05,
            height=0.95,
            corner_radius=0.12,
            fill_color=SURFACE,
            fill_opacity=1.0,
            stroke_color=ACCENT,
            stroke_width=3,
        ).move_to(LEFT * 4.75 + UP * 1.10)
        mill_txt = Text("Moinho de Bolas", font_size=16, weight="BOLD", color=TEXT).move_to(mill)

        cyc = RoundedRectangle(
            width=2.05,
            height=0.95,
            corner_radius=0.12,
            fill_color=SURFACE,
            fill_opacity=1.0,
            stroke_color=GOLD,
            stroke_width=3,
        ).move_to(LEFT * 1.90 + UP * 1.10)
        cyc_txt = Text("Hidrociclone Plitt", font_size=15, weight="BOLD", color=TEXT).move_to(cyc)

        a_feed = Arrow(
            LEFT * 6.65 + UP * 1.10, mill.get_left(), buff=0.06, color=ACCENT, stroke_width=3.5
        )
        t_feed = Text("Feed", font_size=15, weight="BOLD", color=ACCENT).next_to(
            a_feed, UP, buff=0.10
        )

        a_mid = Arrow(mill.get_right(), cyc.get_left(), buff=0.06, color=TEXT, stroke_width=3.5)
        a_ov = Arrow(
            cyc.get_top(), cyc.get_top() + UP * 0.80, buff=0.06, color=OK, stroke_width=3.5
        )
        t_ov = Text("Overflow (P80 = 106,67 um)", font_size=15, weight="BOLD", color=OK).next_to(
            a_ov, UP, buff=0.08
        )

        rec = CurvedArrow(
            cyc.get_bottom() + DOWN * 0.04,
            mill.get_bottom() + DOWN * 0.04,
            angle=-1.10,
            color=GOLD,
            stroke_width=3.5,
        )
        t_rec = Text("Reciclo (Underflow)", font_size=15, weight="BOLD", color=GOLD).next_to(
            rec, DOWN, buff=0.08
        )

        self.play(
            FadeIn(mill, mill_txt, cyc, cyc_txt), Create(a_feed), FadeIn(t_feed), run_time=1.1
        )
        self.play(
            Create(a_mid), Create(a_ov), FadeIn(t_ov), Create(rec), FadeIn(t_rec), run_time=1.3
        )

        # ---- Direita: Curva de convergência do resíduo global (12 iterações -> 2.21e-9 t/h) ----
        axes = Axes(
            x_range=[0, 13, 2],
            y_range=[-10, 2, 2],
            x_length=4.9,
            y_length=3.65,
            axis_config={"color": BORDER, "stroke_width": 2, "include_tip": False},
        ).move_to(RIGHT * 3.95 + UP * 0.55)

        x_lbl = Text("Iteração Wegstein (1 a 12)", font_size=15, color=TEXT).next_to(
            axes, DOWN, buff=0.38
        )
        y_lbl = (
            Text("log10(Resíduo t/h)", font_size=15, color=TEXT)
            .rotate(math.pi / 2)
            .next_to(axes, LEFT, buff=0.52)
        )
        xticks = VGroup(
            *[
                Text(str(k), font_size=14, color=MUTED).next_to(axes.c2p(k, -10), DOWN, buff=0.10)
                for k in [2, 4, 6, 8, 10, 12]
            ]
        )
        yticks = VGroup(
            *[
                Text(f"1e{p}", font_size=14, color=MUTED).next_to(axes.c2p(0, p), LEFT, buff=0.10)
                for p in [-8, -4, 0]
            ]
        )

        tol_line = DashedLine(axes.c2p(0, -8), axes.c2p(12.6, -8), color=OK, stroke_width=2)
        tol_txt = (
            Text("tol < 1e-8 t/h", font_size=14, color=OK)
            .next_to(tol_line, UP, buff=0.06)
            .align_to(tol_line, RIGHT)
        )

        self.play(
            Create(axes),
            FadeIn(x_lbl, y_lbl, xticks, yticks),
            Create(tol_line),
            FadeIn(tol_txt),
            run_time=1.0,
        )

        iters = [
            (1, 1.2),
            (2, 0.4),
            (3, -0.5),
            (4, -1.3),
            (5, -2.2),
            (6, -3.1),
            (7, -4.1),
            (8, -5.0),
            (9, -6.0),
            (10, -7.0),
            (11, -7.9),
            (12, -8.655),
        ]
        pts = [axes.c2p(k, y) for k, y in iters]
        segs = VGroup(
            *[Line(pts[i], pts[i + 1], color=ACCENT, stroke_width=4) for i in range(len(pts) - 1)]
        )
        dots = VGroup(*[Dot(p, color=ACCENT, radius=0.06) for p in pts[:-1]])
        final_dot = Dot(pts[-1], color=OK, radius=0.095)

        self.play(Create(segs), FadeIn(dots), run_time=2.0)
        self.play(FadeIn(final_dot), Indicate(final_dot, color=OK), run_time=0.8)

        # Cartão resumo numérico centralizado acima da zona de legendas (zero corte na borda)
        summary = RoundedRectangle(
            width=12.6,
            height=1.18,
            corner_radius=0.14,
            fill_color=SURFACE,
            fill_opacity=1.0,
            stroke_color=OK,
            stroke_width=2.2,
        ).move_to(DOWN * 1.98)
        s1 = Text(
            (
                "Convergência Oficial: 12 iterações  |  5 correntes  |  "
                "P80 = 106,67 um  |  Resíduo = 2,21e-9 t/h"
            ),
            font_size=16,
            weight="BOLD",
            color=OK,
        ).move_to(summary.get_top() + DOWN * 0.36)
        s2 = Text(
            (
                "Paridade CLI = API = MCP  ·  Aviso: verificado em balanço de massa; "
                "ainda não validado em planta industrial."
            ),
            font_size=14,
            color=GOLD,
        ).next_to(s1, DOWN, buff=0.18)
        self.play(FadeIn(summary, s1, s2), run_time=1.0)
        self.wait(4.5)
