"""Gera pacote pronto para publicação (YouTube, LinkedIn, Instagram Reels/Shorts) a partir dos MP4s.

Uso:
    uv run --no-sync python academy/videos/build_social_pack.py

Para cada episódio encontrado em academy/videos/out/:
  - Gera capa 16:9 (1280x720 JPG) para YouTube e LinkedIn
  - Gera versão vertical 9:16 (1080x1920 MP4, 30 fps) para Instagram Reels e YouTube Shorts
    mantendo a tela real 16:9 100% nítida e sem cortes no centro
  - Gera legendas e textos prontos em academy/videos/out/social/
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "out"
SOCIAL_DIR = OUT_DIR / "social"
LEMO_DIR = Path(os.environ.get("LEMO_OPUSCAR_DIR", r"D:\Repos\lemo-opuscar"))
LEMO_PYTHON = LEMO_DIR / ".venv" / "Scripts" / "python.exe"

EPISODES = [
    {
        "code": "EP01",
        "mp4": "CoreMiner_AI_EP01_Tutorial_PTBR.mp4",
        "srt": "CoreMiner_AI_EP01_Tutorial_PTBR.srt",
        "cover_time": 12.0,
        "badge": "EP01 · COREMINER AI ACADEMY",
        "title_short": "CoreMiner-Sim + IA:\nDo Excel Desorganizado ao Solver Oficial",
        "youtube_title": (
            "CoreMiner-Sim v0.4.0 + IA (EP01): Como conectar agentes de IA "
            "ao solver oficial de processamento mineral"
        ),
        "linkedin_hook": (
            "IA generativa não deve chutar balanço de massa — ela deve acionar um solver "
            "científico oficial.\n\n"
            "No EP01 da CoreMiner AI Academy, mostramos a arquitetura em 3 camadas do "
            "CoreMiner-Sim v0.4.0 (55 equipamentos nativos, 15 ferramentas MCP): "
            "a IA interpreta planilhas desorganizadas, bloqueia inconsistências físicas "
            "(como curvas granulométricas não monotônicas) e delega 100% dos cálculos ao "
            "solver oficial de Wegstein (12 iterações, resíduo 2,21e-9 t/h)."
        ),
        "instagram_caption": (
            "IA na Engenharia Mineral sem alucinação matemática.\n\n"
            "No EP01 da CoreMiner AI Academy, veja como o CoreMiner-Sim v0.4.0 une agentes de IA "
            "ao solver científico oficial (Wegstein, P80, curvas PSD e 55 equipamentos).\n\n"
            "Código aberto no GitHub: github.com/rolympio/CoreMiner-Sim\n\n"
            "#EngenhariaMineral #ProcessamentoMineral #CoreMinerSim #InteligenciaArtificial "
            "#Mineracao #MCP #Python #SimulacaoDeProcessos"
        ),
    },
    {
        "code": "EP02",
        "mp4": "CoreMiner_AI_EP02_Telas_Reais_PTBR.mp4",
        "srt": "CoreMiner_AI_EP02_Telas_Reais_PTBR.srt",
        "cover_time": 6.0,
        "badge": "EP02 · TELAS REAIS AO VIVO",
        "title_short": "CoreMiner v0.4.0 na Prática:\nWeb UI, Excel Add-in e Terminal MCP",
        "youtube_title": (
            "CoreMiner-Sim v0.4.0 na Prática (EP02): Telas Reais do Web UI, "
            "Excel Add-in HTTPS e MCP (Claude + OpenCode)"
        ),
        "linkedin_hook": (
            "Nada de mockup: telas reais em execução do CoreMiner-Sim v0.4.0.\n\n"
            "Neste EP02 da CoreMiner AI Academy, demonstramos ao vivo:\n"
            "1) Simulação de circuito fechado na interface Web v0.4.0 (com síntese CCDS)\n"
            "2) Painel lateral para Microsoft Excel em HTTPS (zero equações em JavaScript)\n"
            "3) Conexão MCP real no Claude Code e OpenCode com paridade de 0,0 µm entre "
            "stdio e HTTP.\n\n"
            "Todas as interfaces acionam o mesmo solver científico oficial."
        ),
        "instagram_caption": (
            "Telas reais do CoreMiner-Sim v0.4.0 rodando ao vivo!\n\n"
            "Web UI + Excel Add-in HTTPS + Claude Code + OpenCode conectados ao mesmo solver "
            "oficial de Wegstein (12 iterações, P80 = 106,67 µm).\n\n"
            "Repositório oficial: github.com/rolympio/CoreMiner-Sim\n\n"
            "#CoreMinerSim #ProcessamentoMineral #EngenhariaDeProcessos #Excel #MCP "
            "#ClaudeCode #OpenCode #Mineracao40"
        ),
    },
    {
        "code": "EP03",
        "mp4": "CoreMiner_AI_EP03_Claude_OpenCode_PTBR.mp4",
        "srt": "CoreMiner_AI_EP03_Claude_OpenCode_PTBR.srt",
        "cover_time": 26.0,
        "badge": "EP03 · CLAUDE CODE & OPENCODE",
        "title_short": "Claude Code + OpenCode via MCP:\nSimulação Mineral 100% Local",
        "youtube_title": (
            "CoreMiner-Sim + Claude Code e OpenCode (EP03): "
            "Conexão MCP 100% Local com 15 Ferramentas Científicas"
        ),
        "linkedin_hook": (
            "Como conectar Claude Code e OpenCode (inclusive modelos locais via Ollama) "
            "ao simulador de processamento mineral CoreMiner-Sim v0.4.0 em 1 comando?\n\n"
            "No EP03 mostramos ao vivo:\n"
            "• Registro MCP stdio local (sem expor servidor HTTP na rede)\n"
            "• Catálogo JSON-RPC com as 15 ferramentas oficiais (incluindo síntese CCDS)\n"
            "• Simulação real via MCP convergindo em 12 iterações (P80 = 106,67 µm, "
            "resíduo 2,21e-9 t/h)."
        ),
        "instagram_caption": (
            "Conecte Claude Code e OpenCode ao CoreMiner-Sim em 1 comando!\n\n"
            "100% local via MCP stdio — seus dados de processo permanecem na estação, "
            "com acesso às 15 ferramentas científicas da v0.4.0.\n\n"
            "Manual completo no GitHub: github.com/rolympio/CoreMiner-Sim\n\n"
            "#ClaudeCode #OpenCode #MCP #CoreMinerSim #EngenhariaMineral "
            "#ProcessamentoMineral #AI #Python"
        ),
    },
    {
        "code": "EP04",
        "mp4": "CoreMiner_AI_EP04_Excel_Copilot365_PTBR.mp4",
        "srt": "CoreMiner_AI_EP04_Excel_Copilot365_PTBR.srt",
        "cover_time": 12.0,
        "badge": "EP04 · EXCEL & COPILOT 365",
        "title_short": "Excel Add-in + Microsoft 365 Copilot:\nDa Planilha ao Hidrociclone Plitt",
        "youtube_title": (
            "CoreMiner-Sim no Excel e Microsoft 365 Copilot (EP04): "
            "Inspeção Segura, Bloqueio de Prompt Injection e Plitt ao Vivo"
        ),
        "linkedin_hook": (
            "Planilha granulométrica desorganizada -> inspeção segura -> cálculo oficial de "
            "P80 -> simulação de Hidrociclone Plitt, tudo dentro do ecossistema Microsoft.\n\n"
            "No EP04 mostramos ao vivo:\n"
            "• Upload no painel Excel Add-in HTTPS com bloqueio automático de prompt injection\n"
            "• Confirmação humana de unidades (mm -> µm) e cálculo oficial de P80 (670,89 µm)\n"
            "• Simulação de Hidrociclone Plitt no solver oficial (zero equações em JS)\n"
            "• Pacote Microsoft 365 Copilot (Declarative Agent + OpenAPI + proxy HTTPS)."
        ),
        "instagram_caption": (
            "CoreMiner-Sim dentro do ecossistema Microsoft (Excel + Copilot 365)!\n\n"
            "Veja ao vivo a inspeção segura de uma planilha desorganizada com bloqueio de "
            "prompt injection, cálculo oficial de P80 e simulação de Hidrociclone Plitt.\n\n"
            "github.com/rolympio/CoreMiner-Sim\n\n"
            "#Microsoft365Copilot #Excel #OfficeJS #CoreMinerSim #EngenhariaMineral "
            "#ProcessamentoMineral #Hidrociclone #SegurancaIA"
        ),
    },
    {
        "code": "EP05",
        "mp4": "CoreMiner_AI_EP05_IDEs_Codex_Antigravity_PTBR.mp4",
        "srt": "CoreMiner_AI_EP05_IDEs_Codex_Antigravity_PTBR.srt",
        "cover_time": 14.0,
        "badge": "EP05 · VS CODE, CODEX & ANTIGRAVITY",
        "title_short": "VS Code, Cursor, Codex e Antigravity:\nMCP + Agent Skills no CoreMiner",
        "youtube_title": (
            "CoreMiner-Sim no VS Code, Cursor, Codex e Antigravity (EP05): "
            "55 Equipamentos, 15 Ferramentas MCP e 20 Demos Reproduzíveis"
        ),
        "linkedin_hook": (
            "Uma única camada aberta (MCP + Agent Skills) conectando VS Code, Cursor, "
            "GitHub Copilot, OpenAI Codex e Google Antigravity ao CoreMiner-Sim v0.4.0.\n\n"
            "No EP05 mostramos ao vivo:\n"
            "• Configuração portável (.vscode/mcp.json + .agents/skills/)\n"
            "• Descoberta automática dos 55 equipamentos nativos e CLI estruturada em JSON\n"
            "• Pipeline completo da planilha desorganizada até o solver oficial (12 iterações, "
            "P80 = 110,25 µm) e catálogo de 20 demonstrações reproduzíveis."
        ),
        "instagram_caption": (
            "VS Code, Cursor, Codex e Google Antigravity conectados ao CoreMiner-Sim!\n\n"
            "55 equipamentos nativos, 15 ferramentas MCP e 20 demos reproduzíveis — "
            "a mesma resposta matemática em qualquer IDE ou agente.\n\n"
            "github.com/rolympio/CoreMiner-Sim\n\n"
            "#VSCode #Cursor #Codex #Antigravity #CoreMinerSim #EngenhariaMineral #MCP"
        ),
    },
    {
        "code": "EP06",
        "mp4": "CoreMiner_AI_EP06_Sintese_CCDS_v040_PTBR.mp4",
        "srt": "CoreMiner_AI_EP06_Sintese_CCDS_v040_PTBR.srt",
        "cover_time": 12.0,
        "badge": "EP06 · SÍNTESE CCDS v0.4.0",
        "title_short": "Síntese de Circuitos de Concentração:\nCCDS v0.4.0 na Web UI e via MCP",
        "youtube_title": (
            "CoreMiner-Sim v0.4.0 (EP06): Síntese Automática de Circuitos de Concentração "
            "(CCDS) na Web UI e via Agentes de IA (MCP)"
        ),
        "linkedin_hook": (
            "Novidade do CoreMiner-Sim v0.4.0: Síntese Automática de Circuitos de Concentração "
            "(CCDS Etapa 2) disponível na Web UI e via MCP (synthesize_circuit).\n\n"
            "No EP06 demonstramos ao vivo:\n"
            "• Estúdio Circuit Design & Optimization com metas de Fe >= 65%, SiO2 <= 6% e P80\n"
            "• 16 regras da gramática de concentração (list_topology_rules)\n"
            "• Execução real de synthesize_circuit e análise de sensibilidade de d50c no solver."
        ),
        "instagram_caption": (
            "Novidade da v0.4.0: Síntese de Circuitos de Concentração (CCDS)!\n\n"
            "Defina metas de Fe, SiO2 e P80 — o CoreMiner-Sim avalia 16 regras de topologia "
            "no solver oficial, na Web UI ou pelo seu agente de IA via MCP.\n\n"
            "github.com/rolympio/CoreMiner-Sim\n\n"
            "#CoreMinerSim #EngenhariaMineral #ProcessamentoMineral #Flotacao #Mineracao "
            "#Otimizacao #MCP #InteligenciaArtificial"
        ),
    },
    {
        "code": "EP07",
        "mp4": "CoreMiner_AI_EP07_ChatGPT_DeepSeek_Manus_PTBR.mp4",
        "srt": "CoreMiner_AI_EP07_ChatGPT_DeepSeek_Manus_PTBR.srt",
        "cover_time": 12.0,
        "badge": "EP07 · CHATGPT, DEEPSEEK & MANUS",
        "title_short": "ChatGPT, DeepSeek e Manus:\nOpenAPI, Ollama Offline e MCP",
        "youtube_title": (
            "CoreMiner-Sim no ChatGPT, DeepSeek e Manus (EP07): "
            "REST OpenAPI, Modelos Locais Offline (Ollama) e Manual de 10 Plataformas"
        ),
        "linkedin_hook": (
            "Nuvem ou 100% offline: conecte ChatGPT, DeepSeek e Manus ao solver oficial do "
            "CoreMiner-Sim v0.4.0.\n\n"
            "No EP07 demonstramos ao vivo:\n"
            "• ChatGPT via contrato OpenAPI 3.1 (18 endpoints FastAPI + POST /api/simulate)\n"
            "• DeepSeek local via Ollama + CLI coreminer --json (zero envio de dados de planta)\n"
            "• Manus via MCP seguro + manual PT-BR dedicado com 10 capítulos por plataforma."
        ),
        "instagram_caption": (
            "ChatGPT, DeepSeek offline (Ollama) e Manus conectados ao CoreMiner-Sim!\n\n"
            "OpenAPI 3.1, CLI JSON e MCP: a mesma simulação científica em qualquer IA.\n\n"
            "github.com/rolympio/CoreMiner-Sim\n\n"
            "#ChatGPT #DeepSeek #Manus #Ollama #CoreMinerSim #EngenhariaMineral #MCP"
        ),
    },
    {
        "code": "EP08",
        "mp4": "CoreMiner_AI_EP08_Calibracao_Plitt_Otimizacao_PTBR.mp4",
        "srt": "CoreMiner_AI_EP08_Calibracao_Plitt_Otimizacao_PTBR.srt",
        "cover_time": 12.0,
        "badge": "EP08 · CALIBRAÇÃO PLITT & OTIMIZAÇÃO",
        "title_short": "Calibração Plitt (F1–F4), Otimização\ne Benchmarks Tier-1 via MCP",
        "youtube_title": (
            "CoreMiner-Sim v0.4.0 (EP08): Calibração de Hidrociclone Plitt (F1–F4), "
            "Otimização de Moagem e Benchmarks Tier-1 ao Vivo"
        ),
        "linkedin_hook": (
            "Três ferramentas científicas avançadas do CoreMiner-Sim v0.4.0 acionadas via MCP:\n\n"
            "1) run_calibration: ajuste dos fatores F1 a F4 do hidrociclone Plitt sobre "
            "curva medida no underflow\n"
            "2) run_optimization: evolução diferencial acoplada ao solver dimensionando "
            "moinho de bolas e hidrociclone para P80 alvo\n"
            "3) run_benchmark: verificação Tier-1 em milissegundos (resíduos < 1e-8 t/h)."
        ),
        "instagram_caption": (
            "Calibração de Hidrociclone Plitt (F1-F4), otimização de moagem e benchmarks "
            "científicos Tier-1 — ao vivo no CoreMiner-Sim v0.4.0!\n\n"
            "github.com/rolympio/CoreMiner-Sim\n\n"
            "#Hidrociclone #Plitt #Moagem #CoreMinerSim #EngenhariaMineral "
            "#ProcessamentoMineral #Otimizacao #Python"
        ),
    },
]


def run(cmd: list[str]) -> None:
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True)  # noqa: S603


def make_cover_and_bg(
    ep: dict[str, object], frame_png: Path, cover_jpg: Path, bg_png: Path
) -> None:
    """Usa Pillow do ambiente Lemo-Opuscar para gerar capa 16:9 (1280x720) e moldura 9:16."""
    helper = SOCIAL_DIR / f"_gen_{ep['code']}.py"
    helper.write_text(
        f"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def load_font(size, bold=False):
    candidates = [
        r"C:\\Windows\\Fonts\\segoeuib.ttf" if bold else r"C:\\Windows\\Fonts\\segoeui.ttf",
        r"C:\\Windows\\Fonts\\arialbd.ttf" if bold else r"C:\\Windows\\Fonts\\arial.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

# 1. Capa 16:9 (1280x720) para YouTube e LinkedIn
frame = Image.open(r"{frame_png}").convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
od = ImageDraw.Draw(overlay)
# Degradê escuro inferior para legibilidade perfeita do título (cobre totalmente a legenda do frame)
for y in range(260, 720):
    alpha = min(253, int(253 * ((y - 260) / 310) ** 0.85))
    od.line([(0, y), (1280, y)], fill=(20, 22, 24, alpha))
# Faixa superior sutil
od.rectangle([0, 0, 1280, 84], fill=(24, 26, 28, 215))
od.line([(0, 84), (1280, 84)], fill=(76, 155, 224, 255), width=3)

comp = Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")
draw = ImageDraw.Draw(comp)
f_badge = load_font(26, bold=True)
f_brand = load_font(24, bold=True)
f_title = load_font(48, bold=True)
f_sub = load_font(26, bold=False)

# Badge dourado no topo
badge_txt = {ep["badge"]!r}
bw = draw.textbbox((0, 0), badge_txt, font=f_badge)[2] + 34
draw.rounded_rectangle([42, 18, 42 + bw, 66], radius=10, fill=(240, 192, 94))
draw.text((59, 25), badge_txt, font=f_badge, fill=(24, 26, 28))
draw.text((925, 26), "CoreMiner-Sim v0.4.0", font=f_brand, fill=(230, 232, 234))

# Título principal em 2 linhas no terço inferior
title_txt = {ep["title_short"]!r}
draw.multiline_text((48, 495), title_txt, font=f_title, fill=(238, 240, 242), spacing=12)
draw.text(
    (48, 646),
    "Solver Científico Oficial · 55 Equipamentos · 15 Ferramentas MCP · Código Aberto",
    font=f_sub,
    fill=(91, 211, 155),
)
comp.save(r"{cover_jpg}", quality=93)

# 2. Fundo vertical 9:16 (1080x1920) para Instagram Reels / YouTube Shorts
bg = Image.new("RGB", (1080, 1920), (30, 32, 34))
bd = ImageDraw.Draw(bg)
bd.rectangle([0, 0, 1080, 420], fill=(24, 26, 28))
bd.line([(0, 420), (1080, 420)], fill=(76, 155, 224), width=4)
bd.line([(0, 1320), (1080, 1320)], fill=(76, 155, 224), width=4)
bd.rectangle([0, 1324, 1080, 1920], fill=(24, 26, 28))

f_v_badge = load_font(30, bold=True)
f_v_title = load_font(46, bold=True)
f_v_sub = load_font(30, bold=False)
f_v_cta = load_font(34, bold=True)

vbw = bd.textbbox((0, 0), badge_txt, font=f_v_badge)[2] + 40
bd.rounded_rectangle([60, 110, 60 + vbw, 168], radius=12, fill=(240, 192, 94))
bd.text((80, 118), badge_txt, font=f_v_badge, fill=(24, 26, 28))
bd.multiline_text((60, 200), title_txt, font=f_v_title, fill=(238, 240, 242), spacing=14)

bd.text(
    (60, 1410),
    "CoreMiner-Sim v0.4.0 · AI-Ready Mineral Processing",
    font=f_v_cta,
    fill=(76, 155, 224),
)
bd.text(
    (60, 1472),
    "55 equipamentos nativos · 15 ferramentas MCP · Wegstein",
    font=f_v_sub,
    fill=(230, 232, 234),
)
bd.text(
    (60, 1532),
    "github.com/rolympio/CoreMiner-Sim",
    font=f_v_cta,
    fill=(91, 211, 155),
)
bg.save(r"{bg_png}")
""",
        encoding="utf-8",
    )
    run([str(LEMO_PYTHON), str(helper)])
    helper.unlink(missing_ok=True)


def main() -> None:
    ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
    SOCIAL_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    md_lines = [
        "# Pacote Editorial Pronto para Publicação — CoreMiner AI Academy (v0.4.0)",
        "",
        "Formatos gerados para cada episódio:",
        "- **YouTube / LinkedIn (16:9 1080p):** vídeo original + capa `1280x720` + legendas `.srt`",
        "- **Instagram Reels / YouTube Shorts (9:16 1080x1920):** tela real preservada sem cortes",
        "",
    ]

    only_codes = {a.upper() for a in sys.argv[1:]}
    for ep in EPISODES:
        src_mp4 = OUT_DIR / str(ep["mp4"])
        if not src_mp4.exists():
            continue
        code = str(ep["code"])
        frame_png = SOCIAL_DIR / f"_{code}_frame.png"
        cover_jpg = SOCIAL_DIR / f"{code}_capa_16x9.jpg"
        bg_png = SOCIAL_DIR / f"_{code}_bg_9x16.png"
        reel_mp4 = SOCIAL_DIR / f"{code}_Reels_Shorts_1080x1920.mp4"

        if not only_codes or code in only_codes or not reel_mp4.exists():
            # Extrai frame limpo para capa
            run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-v",
                    "error",
                    "-ss",
                    f"{ep['cover_time']}",
                    "-i",
                    str(src_mp4),
                    "-frames:v",
                    "1",
                    str(frame_png),
                ]
            )
            make_cover_and_bg(ep, frame_png, cover_jpg, bg_png)

            # Renderiza versão vertical 1080x1920 (tela 16:9 em 1080x608 centralizada em y=566)
            run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-v",
                    "error",
                    "-loop",
                    "1",
                    "-i",
                    str(bg_png),
                    "-i",
                    str(src_mp4),
                    "-filter_complex",
                    "[1:v]scale=1080:608:flags=lanczos[fg];[0:v][fg]overlay=0:566:shortest=1[v]",
                    "-map",
                    "[v]",
                    "-map",
                    "1:a",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-crf",
                    "20",
                    "-c:a",
                    "copy",
                    "-movflags",
                    "+faststart",
                    "-shortest",
                    str(reel_mp4),
                ]
            )
            frame_png.unlink(missing_ok=True)
            bg_png.unlink(missing_ok=True)

        # Legendas de texto individuais por plataforma
        (SOCIAL_DIR / f"{code}_youtube.txt").write_text(
            f"TÍTULO:\n{ep['youtube_title']}\n\nDESCRIÇÃO:\n{ep['linkedin_hook']}\n\n"
            "Repositório oficial e instalador Windows v0.4.0:\n"
            "https://github.com/rolympio/CoreMiner-Sim/releases/tag/v0.4.0\n",
            encoding="utf-8",
        )
        (SOCIAL_DIR / f"{code}_linkedin.txt").write_text(
            f"{ep['linkedin_hook']}\n\n"
            "Repositório oficial (código aberto): https://github.com/rolympio/CoreMiner-Sim\n\n"
            "#EngenhariaMineral #ProcessamentoMineral #CoreMinerSim "
            "#InteligenciaArtificial #Mineracao #MCP #Python\n",
            encoding="utf-8",
        )
        (SOCIAL_DIR / f"{code}_instagram.txt").write_text(
            str(ep["instagram_caption"]) + "\n", encoding="utf-8"
        )

        md_lines.extend(
            [
                f"## {code} — {ep['youtube_title']}",
                f"- Vídeo 16:9: `{src_mp4.name}`",
                f"- Reels/Shorts 9:16: `{reel_mp4.name}`",
                f"- Capa 16:9: `{cover_jpg.name}`",
                f"- Legendas: `{ep['srt']}`",
                "",
                "### LinkedIn",
                str(ep["linkedin_hook"]),
                "",
                "### Instagram",
                str(ep["instagram_caption"]),
                "",
            ]
        )
        results.append(
            {
                "code": code,
                "cover_jpg": str(cover_jpg),
                "reel_mp4": str(reel_mp4),
                "reel_mb": round(reel_mp4.stat().st_size / (1024 * 1024), 2),
            }
        )

    pack_md = SOCIAL_DIR / "PACOTE_EDITORIAL_PUBLICACAO.md"
    pack_md.write_text("\n".join(md_lines), encoding="utf-8")
    print(json.dumps({"pack_md": str(pack_md), "episodes": results}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
