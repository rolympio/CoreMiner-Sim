"""Construtor reproduzível do EP04 (Excel Add-in + Microsoft 365 Copilot + Manim + ElevenLabs v4).

Uso:
    uv run --no-sync python academy/videos/build_ep04_excel_copilot.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from tts_elevenlabs import (
    DEFAULT_MODEL_ID,
    DEFAULT_VOICE_ID,
    probe_duration,
    synthesize_elevenlabs_v4,
)

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
OUT_DIR = HERE / "out"
TTS_CACHE = OUT_DIR / "_tts_cache"
LEMO_DIR = Path(os.environ.get("LEMO_OPUSCAR_DIR", r"D:\Repos\lemo-opuscar"))
LEMO_PYTHON = LEMO_DIR / ".venv" / "Scripts" / "python.exe"
RECORDER_MJS = HERE / "ep04_excel_copilot" / "record_ep04_screens.mjs"
MANIM_SCRIPT = HERE / "manim_scenes" / "ep03_ep04_scenes.py"

FPS = 30
XFADE_DUR = 0.40

SEGMENTS = [
    {
        "id": "ep04_01_excel_inspect",
        "tts": (
            "Neste episódio, veja na prática o suplemento CoreMiner para Excel em HTTPS. "
            "Após confirmar a conexão com a versão zero ponto quatro, carregamos uma planilha "
            "granulométrica desorganizada. O backend identifica as colunas automaticamente, "
            "bloqueia uma tentativa de prompt injection e exibe uma prévia segura."
        ),
        "subtitles": [
            (0.0, 0.48, "EP04: painel real do Excel Add-in conectado ao CoreMiner v0.4.0."),
            (0.48, 1.0, "Inspeção segura ao vivo: detecção de unidades e bloqueio de injeção."),
        ],
    },
    {
        "id": "ep04_02_excel_sim",
        "tts": (
            "Em seguida, informamos as vazões reais de sólidos e água, confirmamos o mapeamento "
            "e validamos a curva granulométrica com cálculo oficial do P oitenta. "
            "Com um clique, o painel executa o hidrociclone Plitt no solver oficial "
            "e retorna as correntes calculadas prontas para exportar em uma nova aba."
        ),
        "subtitles": [
            (0.0, 0.48, "Mapeamento assistido + confirmação humana + P80 oficial no backend."),
            (0.48, 1.0, "Hidrociclone Plitt ao vivo com os dados importados da planilha."),
        ],
    },
    {
        "id": "ep04_03_copilot365",
        "tts": (
            "Para ambientes corporativos com Microsoft 365 Copilot, o pacote traz o agente "
            "declarativo, o plugin OpenAPI com cinco operações e o manifesto do Excel — "
            "todos validados contra os schemas oficiais da Microsoft, junto aos testes "
            "de segurança do proxy HTTPS."
        ),
        "subtitles": [
            (0.0, 0.50, "Pacote M365 Copilot: declarativeAgent.json + ai-plugin.json + OpenAPI."),
            (0.50, 1.0, "Manifestos validados e suíte de segurança do proxy HTTPS aprovada."),
        ],
    },
    {
        "id": "ep04_04_manim",
        "tts": (
            "Da planilha desorganizada até a nova aba auditável, nenhuma equação roda em "
            "JavaScript e o arquivo original nunca é alterado. "
            "Excel, Copilot e CoreMiner-Sim trabalhando juntos com rigor científico."
        ),
        "subtitles": [
            (0.0, 0.52, "Planilha -> Excel / Copilot 365 -> Proxy HTTPS -> Solver Oficial."),
            (0.52, 1.0, "Zero equações em JavaScript e planilha original sempre preservada."),
        ],
    },
]


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)  # noqa: S603


def fmt_srt_time(sec: float) -> str:
    ms = round(sec * 1000)
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def detect_first_nonwhite_sec(src: Path, min_trim: float = 0.0) -> float:
    ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
    raw = subprocess.check_output(  # noqa: S603
        [
            ffmpeg_bin,
            "-v",
            "error",
            "-i",
            str(src),
            "-vf",
            "fps=10,scale=64:36,format=gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frame_size = 64 * 36
    for idx in range(len(raw) // frame_size):
        chunk = raw[idx * frame_size : (idx + 1) * frame_size]
        if (sum(chunk) / frame_size) < 210.0:
            return max(min_trim, idx / 10.0 + 0.25)
    return min_trim


def assert_no_white_frames(video_path: Path, max_luma: float = 220.0) -> None:
    ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
    raw = subprocess.check_output(  # noqa: S603
        [
            ffmpeg_bin,
            "-v",
            "error",
            "-i",
            str(video_path),
            "-vf",
            "fps=4,scale=64:36,format=gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frame_size = 64 * 36
    bad = []
    for idx in range(len(raw) // frame_size):
        chunk = raw[idx * frame_size : (idx + 1) * frame_size]
        mean_luma = sum(chunk) / frame_size
        if mean_luma > max_luma:
            bad.append((round(idx / 4.0, 2), round(mean_luma, 1)))
    if bad:
        raise RuntimeError(f"Frames brancos detectados em {video_path.name}: {bad[:8]}")


def fit_video_to_dur(src: Path, dst: Path, target_dur: float, trim_start: float = 0.0) -> None:
    ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
    raw_dur = max(0.1, probe_duration(src) - trim_start)
    if raw_dur < target_dur:
        pad = target_dur - raw_dur
        vf = (
            f"tpad=stop_mode=clone:stop_duration={pad:.3f},"
            f"fps={FPS},scale=1920:1080:flags=lanczos,setsar=1"
        )
    else:
        vf = f"fps={FPS},scale=1920:1080:flags=lanczos,setsar=1"
    cmd = [ffmpeg_bin, "-y", "-v", "error"]
    if trim_start > 0:
        cmd.extend(["-ss", f"{trim_start:.3f}"])
    cmd.extend(
        [
            "-i",
            str(src),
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
            str(dst),
        ]
    )
    run(cmd)


def mix_audio(voice_wavs: list[tuple[Path, float]], work: Path) -> Path:
    mix_script = work / "mix_ep04.py"
    mixed_wav = work / "master_audio.wav"
    manifest = [{"wav": str(p), "dur": d} for p, d in voice_wavs]
    (work / "audio_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    mix_script.write_text(
        f"""
import json
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
items = json.loads(Path(r"{work / "audio_manifest.json"}").read_text(encoding="utf-8"))
total_dur = sum(x["dur"] for x in items) + 0.25
n = int(total_dur * SR)
voice_buf = np.zeros((n, 2), dtype=np.float64)
bed_buf = np.zeros((n, 2), dtype=np.float64)

t = np.arange(n) / SR
bed_mono = (
    0.013 * np.sin(2 * np.pi * 220.0 * t)
    + 0.009 * np.sin(2 * np.pi * 329.63 * t)
    + 0.007 * np.sin(2 * np.pi * 440.0 * t)
) * np.minimum(1.0, t / 1.0) * np.minimum(1.0, (total_dur - t) / 1.2)
bed_buf[:, 0] = bed_mono
bed_buf[:, 1] = bed_mono

cursor = 0.0
for idx, it in enumerate(items):
    data, _ = sf.read(it["wav"], dtype="float64", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    start = int(cursor * SR)
    end = min(n, start + len(data))
    voice_buf[start:end] += data[: end - start]
    if idx > 0:
        hit_len = int(0.12 * SR)
        ht = np.arange(hit_len) / SR
        chime = 0.07 * np.sin(2 * np.pi * (523.25 + idx * 55.0) * ht) * np.exp(-ht * 25.0)
        h_end = min(n, start + hit_len)
        bed_buf[start:h_end, 0] += chime[: h_end - start]
        bed_buf[start:h_end, 1] += chime[: h_end - start]
    cursor += it["dur"]

peak_v = np.max(np.abs(voice_buf)) or 1.0
voice_norm = np.tanh((voice_buf / peak_v) * 1.35) * 0.78
mix = voice_norm + bed_buf * 0.65
peak_m = np.max(np.abs(mix)) or 1.0
if peak_m > 0.95:
    mix = mix * (0.95 / peak_m)
sf.write(r"{mixed_wav}", mix.astype(np.float32), SR)
print("MIX_EP04_OK", round(total_dur, 2))
""",
        encoding="utf-8",
    )
    run([str(LEMO_PYTHON), str(mix_script)])
    return mixed_wav


def main() -> None:
    if not LEMO_PYTHON.exists():
        raise SystemExit(f"Ambiente Lemo-Opuscar não encontrado em {LEMO_PYTHON}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    work = OUT_DIR / "_work_ep04"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    # Gera planilha sintética desorganizada oficial (zero dados privados)
    sys.path.insert(0, str(REPO_ROOT / "examples" / "ai"))
    from demo_01_messy_spreadsheet_e2e import build_synthetic_messy_lab_xlsx

    xlsx_path = work / "ensaio_lab_sintetico.xlsx"
    xlsx_path.write_bytes(build_synthetic_messy_lab_xlsx())

    voice_wavs: list[tuple[Path, float]] = []
    srt_entries: list[tuple[float, float, str]] = []
    cursor = 0.0
    for seg in SEGMENTS:
        wav, dur = synthesize_elevenlabs_v4(seg["id"], seg["tts"], work, TTS_CACHE)
        voice_wavs.append((wav, dur))
        span = max(2.0, dur - 0.35)
        for rel_a, rel_b, line in seg["subtitles"]:
            t0 = cursor + rel_a * span
            t1 = cursor + rel_b * span - 0.06
            srt_entries.append((t0, max(t0 + 1.5, t1), line))
        cursor += dur

    d_inspect, d_sim, d_copilot, d_manim = [d for _, d in voice_wavs]

    node_bin = shutil.which("node") or "node"
    rec_out = subprocess.check_output(  # noqa: S603
        [
            node_bin,
            str(RECORDER_MJS),
            str(work),
            str(xlsx_path),
            f"{d_inspect:.2f}",
            f"{d_sim:.2f}",
            f"{d_copilot:.2f}",
        ],
        cwd=REPO_ROOT,
        text=True,
    ).strip()
    rec_paths = json.loads(rec_out.splitlines()[-1])

    manim_dir = work / "manim_media"
    uv_bin = shutil.which("uv") or "uv"
    run(
        [
            uv_bin,
            "run",
            "--with",
            "manim",
            "manim",
            "-qh",
            "--fps",
            str(FPS),
            "--media_dir",
            str(manim_dir),
            str(MANIM_SCRIPT),
            "PipelineExcelCopilot",
        ],
        cwd=REPO_ROOT,
    )
    manim_mp4 = next(manim_dir.rglob("PipelineExcelCopilot.mp4"))

    half_f = XFADE_DUR / 2.0
    inspect_trim = detect_first_nonwhite_sec(
        Path(rec_paths["inspectVid"]), min_trim=float(rec_paths.get("inspectReadySec", 1.5))
    )
    sim_trim = detect_first_nonwhite_sec(
        Path(rec_paths["simVid"]), min_trim=float(rec_paths.get("simReadySec", 2.0))
    )
    copilot_trim = detect_first_nonwhite_sec(
        Path(rec_paths["copilotVid"]), min_trim=float(rec_paths.get("copilotReadySec", 0.5))
    )
    print(
        f"Trims EP04 (zero branco): inspect={inspect_trim:.2f}s, "
        f"sim={sim_trim:.2f}s, copilot={copilot_trim:.2f}s",
        flush=True,
    )

    norm_parts = []
    part_specs = [
        (Path(rec_paths["inspectVid"]), d_inspect + half_f, inspect_trim),
        (Path(rec_paths["simVid"]), d_sim + XFADE_DUR, sim_trim),
        (Path(rec_paths["copilotVid"]), d_copilot + XFADE_DUR, copilot_trim),
        (manim_mp4, d_manim + half_f, 0.0),
    ]
    for idx, (src, dur, trim_s) in enumerate(part_specs, start=1):
        dst = work / f"part_{idx:02d}.mp4"
        fit_video_to_dur(src, dst, dur, trim_start=trim_s)
        assert_no_white_frames(dst)
        norm_parts.append(dst)

    srt_path = OUT_DIR / "CoreMiner_AI_EP04_Excel_Copilot365_PTBR.srt"
    vtt_path = OUT_DIR / "CoreMiner_AI_EP04_Excel_Copilot365_PTBR.vtt"
    srt_lines: list[str] = []
    vtt_lines = ["WEBVTT", ""]
    for i, (t0, t1, txt) in enumerate(srt_entries, start=1):
        srt_lines.extend([str(i), f"{fmt_srt_time(t0)} --> {fmt_srt_time(t1)}", txt, ""])
        v0 = fmt_srt_time(t0).replace(",", ".")
        v1 = fmt_srt_time(t1).replace(",", ".")
        vtt_lines.extend([f"{v0} --> {v1}", txt, ""])
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    vtt_path.write_text("\n".join(vtt_lines), encoding="utf-8")

    sub_dir = HERE / "ep04_excel_copilot" / "subtitles"
    sub_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(srt_path, sub_dir / srt_path.name)
    shutil.copy2(vtt_path, sub_dir / vtt_path.name)

    off1 = d_inspect - half_f
    off2 = d_inspect + d_sim - half_f
    off3 = d_inspect + d_sim + d_copilot - half_f
    xfade_filter = (
        f"[0:v][1:v]xfade=transition=fade:duration={XFADE_DUR:.2f}:offset={off1:.3f}[v01];"
        f"[v01][2:v]xfade=transition=fade:duration={XFADE_DUR:.2f}:offset={off2:.3f}[v012];"
        f"[v012][3:v]xfade=transition=fade:duration={XFADE_DUR:.2f}:offset={off3:.3f},"
        "format=yuv420p[vout]"
    )
    ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
    concat_mp4 = work / "concat_silent.mp4"
    run(
        [
            ffmpeg_bin,
            "-y",
            "-v",
            "error",
            "-i",
            str(norm_parts[0]),
            "-i",
            str(norm_parts[1]),
            "-i",
            str(norm_parts[2]),
            "-i",
            str(norm_parts[3]),
            "-filter_complex",
            xfade_filter,
            "-map",
            "[vout]",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            str(concat_mp4),
        ]
    )

    mixed_wav = mix_audio(voice_wavs, work)
    final_mp4 = OUT_DIR / "CoreMiner_AI_EP04_Excel_Copilot365_PTBR.mp4"
    srt_escaped = srt_path.as_posix().replace(":", r"\:")
    sub_style = (
        "FontName=Segoe UI,FontSize=13,PrimaryColour=&H00EAE8E6,"
        "BackColour=&HB41E2022,BorderStyle=3,Outline=1,Shadow=0,"
        "Alignment=2,MarginV=12,MarginL=40,MarginR=40"
    )
    run(
        [
            ffmpeg_bin,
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

    assert_no_white_frames(final_mp4)
    total_final = probe_duration(final_mp4)
    sheet_png = OUT_DIR / "contact_sheet_ep04.png"
    fps_sample = 12.0 / max(1.0, total_final)
    run(
        [
            ffmpeg_bin,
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
        "voice": (
            f"ElevenLabs {os.environ.get('COREMINER_ELEVEN_MODEL_ID', DEFAULT_MODEL_ID)} "
            f"({os.environ.get('COREMINER_ELEVEN_VOICE_ID', DEFAULT_VOICE_ID)})"
        ),
    }
    print(json.dumps(meta, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
