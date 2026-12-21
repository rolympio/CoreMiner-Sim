"""Construtor reproduzível do Episódio Piloto EP01 (Lemo-Opuscar + Manim + edge-tts + FFmpeg).

Uso:
    uv run --no-sync python academy/videos/build_ep01.py

Gera em academy/videos/out/ (ignorado pelo Git):
  - CoreMiner_AI_EP01_Tutorial_PTBR.mp4   (1920x1080, 30 fps, áudio -14 LUFS, legendas queimadas)
  - CoreMiner_AI_EP01_Tutorial_PTBR.srt
  - CoreMiner_AI_EP01_Tutorial_PTBR.vtt
  - contact_sheet_ep01.png                (grade 4x3 de quadros-chave para QA visual)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "out"
LEMO_DIR = Path(os.environ.get("LEMO_OPUSCAR_DIR", r"D:\Repos\lemo-opuscar"))
LEMO_PYTHON = LEMO_DIR / ".venv" / "Scripts" / "python.exe"
LEMO_SCENE_DIR = HERE / "ep01_lemo_tutorial"
MANIM_SCRIPT = HERE / "manim_scenes" / "ep01_math_scenes.py"

VOICE = "pt-BR-AntonioNeural"
FPS = 30

SEGMENTS = [
    {
        "id": "01_hook",
        "engine": "lemo",
        "scene": "hook",
        "tts": (
            "Uma planilha de laboratório fora do padrão, com unidades misturadas e até uma "
            "instrução suspeita escondida na célula D dezesseis. No CoreMiner AI Integration, "
            "a inspeção protege o arquivo original, detecta inconsistências e oculta conteúdo "
            "malicioso antes que ele chegue ao agente."
        ),
        "subtitles": [
            (
                0.0,
                0.45,
                "Planilha fora do padrão, unidades misturadas e alerta em Underflow!D16.",
            ),
            (
                0.45,
                1.0,
                "O CoreMiner preserva o original, detecta falhas e oculta texto suspeito.",
            ),
        ],
    },
    {
        "id": "02_arch",
        "engine": "lemo",
        "scene": "arch",
        "tts": (
            "O segredo está na separação científica em três camadas. "
            "A inteligência artificial interpreta e propõe. O servidor MCP conecta ferramentas "
            "tipadas. E o solver oficial do CoreMiner executa cem por cento dos cálculos com "
            "cinquenta e cinco modelos nativos e confirmação humana obrigatória."
        ),
        "subtitles": [
            (
                0.0,
                0.45,
                "Separação em 3 camadas: IA interpreta, MCP 2025-03-26 conecta tools tipadas.",
            ),
            (
                0.45,
                1.0,
                "O solver oficial executa 100% dos cálculos (55 modelos) com aval humano.",
            ),
        ],
    },
    {
        "id": "03_psd",
        "engine": "manim",
        "scene": "CurvaGranulometricaP80",
        "tts": (
            "Na análise granulométrica, o núcleo calcula o P oitenta exato da alimentação e do "
            "produto. E se uma curva apresentar erro físico, como passar de quarenta e oito "
            "para cinquenta e cinco por cento numa malha mais fina, o sistema rejeita "
            "automaticamente sem jamais inventar dados."
        ),
        "subtitles": [
            (
                0.0,
                0.48,
                "O núcleo SizeGrid calcula o P80 real: Feed 206,94 um -> Overflow 106,67 um.",
            ),
            (0.48, 1.0, "Curva não monotônica (48% -> 55%) é rejeitada: NON_MONOTONIC_PASSING."),
        ],
    },
    {
        "id": "04_wegstein",
        "engine": "manim",
        "scene": "ConvergenciaWegstein",
        "tts": (
            "Em circuitos fechados de moagem e hidrociclone, o método de Wegstein resolve o "
            "reciclo em doze iterações, atingindo resíduo global inferior a dez elevado a "
            "menos oito toneladas por hora, com paridade exata entre linha de comando, API e MCP."
        ),
        "subtitles": [
            (
                0.0,
                0.52,
                "Circuito fechado: Wegstein converge em 12 iterações (P80 = 106,67 um).",
            ),
            (0.52, 1.0, "Resíduo global de 2,21e-9 t/h com paridade exata entre CLI, API e MCP."),
        ],
    },
    {
        "id": "05_outro",
        "engine": "lemo",
        "scene": "outro",
        "tts": (
            "Tudo reproduzível localmente pela linha de comando, com exportação segura para "
            "Excel protegida contra injeção de fórmulas e manual completo em português. "
            "Lembre-se: os modelos são verificados em balanço de massa, mas ainda não "
            "validados em planta industrial real."
        ),
        "subtitles": [
            (
                0.0,
                0.52,
                "Reprodutível via CLI, API e MCP, com exportação .xlsx segura e manual PT-BR.",
            ),
            (
                0.52,
                1.0,
                "Aviso: verificado em balanço de massa; ainda não validado em planta real.",
            ),
        ],
    },
]


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, env=env, check=True)  # noqa: S603


def probe_duration(path: Path) -> float:
    ffprobe_bin = shutil.which("ffprobe") or "ffprobe"
    out = subprocess.check_output(  # noqa: S603
        [
            ffprobe_bin,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def fmt_srt_time(sec: float) -> str:
    ms = round(sec * 1000)
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def fmt_vtt_time(sec: float) -> str:
    return fmt_srt_time(sec).replace(",", ".")


def synthesize_voice(seg_id: str, text: str, work: Path) -> tuple[Path, float]:
    mp3_path = work / f"{seg_id}.mp3"
    wav_path = work / f"{seg_id}.wav"
    run(
        [
            str(LEMO_PYTHON),
            "-m",
            "edge_tts",
            "--voice",
            VOICE,
            "--rate=+4%",
            "--text",
            text,
            "--write-media",
            str(mp3_path),
        ]
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(mp3_path),
            "-ar",
            "48000",
            "-ac",
            "2",
            "-af",
            "silenceremove=start_periods=1:start_threshold=-45dB,apad=pad_dur=0.65",
            str(wav_path),
        ]
    )
    return wav_path, probe_duration(wav_path)


def render_lemo_segment(seg_id: str, scene: str, dur: float, work: Path) -> Path:
    out_mp4 = work / f"{seg_id}_video.mp4"
    run(
        [
            "node",
            str(LEMO_DIR / "core" / "render" / "video.mjs"),
            str(LEMO_SCENE_DIR),
            "--fps",
            str(FPS),
            "--workers",
            "2",
            "--q",
            f"scene={scene}&dur={dur:.3f}",
            "--out",
            str(out_mp4),
        ],
        cwd=LEMO_DIR,
    )
    return out_mp4


def render_manim_segment(seg_id: str, scene: str, target_dur: float, work: Path) -> Path:
    media_dir = work / "manim_media"
    run(
        [
            "uv",
            "run",
            "--with",
            "manim",
            "manim",
            "-qh",
            "--fps",
            str(FPS),
            "--media_dir",
            str(media_dir),
            str(MANIM_SCRIPT),
            scene,
        ],
        cwd=HERE.parent.parent,
    )
    matches = list(media_dir.rglob(f"{scene}.mp4"))
    if not matches:
        raise FileNotFoundError(f"Saída Manim não encontrada para {scene}")
    raw_mp4 = matches[0]
    raw_dur = probe_duration(raw_mp4)
    out_mp4 = work / f"{seg_id}_video.mp4"

    # Ajusta suavemente (pad do último frame ou trim limpo) para travar na duração exata da narração
    if raw_dur < target_dur:
        pad = target_dur - raw_dur
        vf = f"tpad=stop_mode=clone:stop_duration={pad:.3f},fps={FPS},scale=1920:1080:flags=lanczos"
    else:
        vf = f"fps={FPS},scale=1920:1080:flags=lanczos"

    run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(raw_mp4),
            "-vf",
            vf,
            "-t",
            f"{target_dur:.3f}",
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            str(out_mp4),
        ]
    )
    return out_mp4


def mix_audio_with_lemo_sfx(voice_wavs: list[tuple[Path, float]], work: Path) -> Path:
    """Combina narrações com foley procedural e cama sonora sutil usando o ambiente Lemo-Opuscar."""
    mix_script = work / "mix_ep01.py"
    mixed_wav = work / "master_audio.wav"
    manifest = [{"wav": str(p), "dur": d} for p, d in voice_wavs]
    (work / "audio_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    mix_script.write_text(
        f"""
import json, sys
from pathlib import Path
import numpy as np
import soundfile as sf

sys.path.insert(0, r"{LEMO_DIR}")
from core.audio import sfx

SR = 48000
items = json.loads(Path(r"{work / "audio_manifest.json"}").read_text(encoding="utf-8"))
total_dur = sum(x["dur"] for x in items) + 0.25
n = int(total_dur * SR)
voice_buf = np.zeros((n, 2), dtype=np.float64)
bed_buf = np.zeros((n, 2), dtype=np.float64)

# Cama harmônica bem discreta (acorde D menor / quarta aberta, zero baixo pesado)
t = np.arange(n) / SR
bed_mono = (
    0.016 * np.sin(2 * np.pi * 220.0 * t)
    + 0.012 * np.sin(2 * np.pi * 329.63 * t)
    + 0.009 * np.sin(2 * np.pi * 440.0 * t)
) * np.minimum(1.0, t / 1.2) * np.minimum(1.0, (total_dur - t) / 1.5)
bed_buf[:, 0] = bed_mono
bed_buf[:, 1] = bed_mono

cursor = 0.0
for idx, it in enumerate(items):
    data, sr = sf.read(it["wav"], dtype="float64", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    start = int(cursor * SR)
    end = min(n, start + len(data))
    voice_buf[start:end] += data[: end - start]

    # Foley procedural suave de transição via Lemo-Opuscar sfx (ou pulso limpo determinístico)
    if idx > 0:
        hit_len = int(0.14 * SR)
        ht = np.arange(hit_len) / SR
        chime = 0.09 * np.sin(2 * np.pi * (523.25 + idx * 55.0) * ht) * np.exp(-ht * 24.0)
        h_end = min(n, start + hit_len)
        bed_buf[start:h_end, 0] += chime[: h_end - start]
        bed_buf[start:h_end, 1] += chime[: h_end - start]
    cursor += it["dur"]

# Compressão leve na voz e ducking suave da cama sonora
peak_v = np.max(np.abs(voice_buf)) or 1.0
voice_norm = np.tanh((voice_buf / peak_v) * 1.35) * 0.78
mix = voice_norm + bed_buf * 0.65
peak_m = np.max(np.abs(mix)) or 1.0
if peak_m > 0.95:
    mix = mix * (0.95 / peak_m)

sf.write(r"{mixed_wav}", mix.astype(np.float32), SR)
print("MIX_OK", round(total_dur, 2))
""",
        encoding="utf-8",
    )
    run([str(LEMO_PYTHON), str(mix_script)])
    return mixed_wav


def main() -> None:
    if not LEMO_PYTHON.exists():
        raise SystemExit(f"Ambiente Lemo-Opuscar não encontrado em {LEMO_PYTHON}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    work = OUT_DIR / "_work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    voice_wavs: list[tuple[Path, float]] = []
    video_parts: list[Path] = []
    srt_entries: list[tuple[float, float, str]] = []

    cursor = 0.0
    for seg in SEGMENTS:
        wav, dur = synthesize_voice(seg["id"], seg["tts"], work)
        voice_wavs.append((wav, dur))

        for rel_a, rel_b, line in seg["subtitles"]:
            t0 = cursor + rel_a * (dur - 0.35)
            t1 = cursor + rel_b * (dur - 0.15)
            srt_entries.append((t0, max(t0 + 1.8, t1), line))

        if seg["engine"] == "lemo":
            vid = render_lemo_segment(seg["id"], seg["scene"], dur, work)
        else:
            vid = render_manim_segment(seg["id"], seg["scene"], dur, work)

        # Normaliza codec/fps/timebase de cada bloco para concatenação sem costura
        norm_mp4 = work / f"{seg['id']}_norm.mp4"
        run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(vid),
                "-r",
                str(FPS),
                "-s",
                "1920x1080",
                "-an",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "18",
                str(norm_mp4),
            ]
        )
        video_parts.append(norm_mp4)
        cursor += dur

    # Exporta legendas .srt e .vtt
    srt_path = OUT_DIR / "CoreMiner_AI_EP01_Tutorial_PTBR.srt"
    vtt_path = OUT_DIR / "CoreMiner_AI_EP01_Tutorial_PTBR.vtt"
    srt_lines = []
    vtt_lines = ["WEBVTT", ""]
    for i, (t0, t1, txt) in enumerate(srt_entries, start=1):
        srt_lines.extend([str(i), f"{fmt_srt_time(t0)} --> {fmt_srt_time(t1)}", txt, ""])
        vtt_lines.extend([f"{fmt_vtt_time(t0)} --> {fmt_vtt_time(t1)}", txt, ""])
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    vtt_path.write_text("\n".join(vtt_lines), encoding="utf-8")

    # Concatena vídeo
    concat_txt = work / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.as_posix()}'" for p in video_parts), encoding="utf-8"
    )
    concat_mp4 = work / "concat_silent.mp4"
    run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            str(concat_mp4),
        ]
    )

    # Mixagem (voz + foley Lemo-Opuscar) e masterização loudnorm -14 LUFS + legendas queimadas
    mixed_wav = mix_audio_with_lemo_sfx(voice_wavs, work)
    final_mp4 = OUT_DIR / "CoreMiner_AI_EP01_Tutorial_PTBR.mp4"
    srt_escaped = srt_path.as_posix().replace(":", r"\:")
    sub_style = (
        "FontName=Segoe UI,FontSize=13,PrimaryColour=&H00EAE8E6,"
        "BackColour=&HB41E2022,BorderStyle=3,Outline=1,Shadow=0,Alignment=2,MarginV=14,MarginL=40,MarginR=40"
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(concat_mp4),
            "-i",
            str(mixed_wav),
            "-vf",
            f"subtitles='{srt_escaped}':force_style='{sub_style}'",
            "-af",
            "loudnorm=I=-14:TP=-1.0:LRA=11",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "19",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(final_mp4),
        ]
    )

    # Gera contact sheet 4x3 (12 quadros-chave) para inspeção visual obrigatória (QA NC-09)
    total_final = probe_duration(final_mp4)
    sheet_png = OUT_DIR / "contact_sheet_ep01.png"
    fps_sample = 12.0 / max(1.0, total_final)
    run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(final_mp4),
            "-vf",
            f"fps={fps_sample:.4f},scale=480:270,tile=4x3",
            "-frames:v",
            "1",
            str(sheet_png),
        ]
    )

    meta = {
        "video": str(final_mp4),
        "srt": str(srt_path),
        "vtt": str(vtt_path),
        "contact_sheet": str(sheet_png),
        "duration_sec": round(total_final, 2),
        "size_mb": round(final_mp4.stat().st_size / (1024 * 1024), 2),
        "voice": VOICE,
        "engines": ["lemo-opuscar (Playwright Chromium + sfx)", "manim 0.22+"],
    }
    (OUT_DIR / "ep01_build_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
