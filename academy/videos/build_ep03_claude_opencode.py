"""Construtor reproduzível do EP03 (Claude Code + OpenCode ao vivo + Manim + ElevenLabs v4).

Uso:
    uv run --no-sync python academy/videos/build_ep03_claude_opencode.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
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
RECORDER_MJS = HERE / "ep03_claude_opencode" / "record_ep03_screens.mjs"
MANIM_SCRIPT = HERE / "manim_scenes" / "ep03_ep04_scenes.py"

FPS = 30
XFADE_DUR = 0.40

SEGMENTS = [
    {
        "id": "ep03_01_setup",
        "tts": (
            "Neste episódio da Academia CoreMiner, vamos conectar o Claude Code e o OpenCode "
            "diretamente ao solver oficial do CoreMiner-Sim, versão zero ponto quatro. "
            "Com apenas um comando MCP via stdio, seus dados permanecem cem por cento locais, "
            "sem precisar expor servidor na rede."
        ),
        "subtitles": [
            (0.0, 0.50, "EP03: conectando Claude Code e OpenCode ao CoreMiner-Sim v0.4.0."),
            (0.50, 1.0, "Registro MCP stdio local: 1 comando, sem expor servidor na rede."),
        ],
    },
    {
        "id": "ep03_02_claude",
        "tts": (
            "Na tela real do terminal, vemos o Claude Code com o servidor CoreMiner ativo e "
            "conectado. Ao consultar o catálogo JSON-RPC, ele lista automaticamente as quinze "
            "ferramentas oficiais — desde inspeção segura de planilhas até simulação de "
            "circuitos e síntese de concentração."
        ),
        "subtitles": [
            (0.0, 0.48, "Tela real: claude mcp get coreminer confirmado e conectado."),
            (0.48, 1.0, "Catálogo MCP JSON-RPC real: 15 ferramentas oficiais na v0.4.0."),
        ],
    },
    {
        "id": "ep03_03_opencode",
        "tts": (
            "Agora veja o OpenCode conectado pelo arquivo opencode ponto json. "
            "Ao chamar o solver oficial via MCP, o circuito fechado converge em doze iterações, "
            "com P oitenta de cento e seis vírgula sessenta e sete micrômetros e resíduo de "
            "dois vírgula dois vezes dez elevado a menos nove toneladas por hora."
        ),
        "subtitles": [
            (0.0, 0.48, "Tela real: opencode mcp list confirmado com coreminer connected."),
            (0.48, 1.0, "Solver oficial via MCP: 12 iterações, P80 = 106,67 um, CCDS ativo."),
        ],
    },
    {
        "id": "ep03_04_manim",
        "tts": (
            "Tanto no Claude Code quanto no OpenCode — inclusive com modelos locais via Ollama — "
            "o fluxo é o mesmo: o agente interpreta a engenharia, e o CoreMiner executa a "
            "matemática oficial com paridade exata de zero micrômetro entre stdio e HTTP."
        ),
        "subtitles": [
            (0.0, 0.52, "Claude Code, OpenCode e modelos locais usam o mesmo solver Wegstein."),
            (0.52, 1.0, "Privacidade local total e paridade comprovada (0,0 um stdio == HTTP)."),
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
    mix_script = work / "mix_ep03.py"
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
print("MIX_EP03_OK", round(total_dur, 2))
""",
        encoding="utf-8",
    )
    run([str(LEMO_PYTHON), str(mix_script)])
    return mixed_wav


def main() -> None:
    if not LEMO_PYTHON.exists():
        raise SystemExit(f"Ambiente Lemo-Opuscar não encontrado em {LEMO_PYTHON}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    work = OUT_DIR / "_work_ep03"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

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

    d_setup, d_claude, d_oc, d_manim = [d for _, d in voice_wavs]

    node_bin = shutil.which("node") or "node"
    rec_out = subprocess.check_output(  # noqa: S603
        [
            node_bin,
            str(RECORDER_MJS),
            str(work),
            f"{d_setup:.2f}",
            f"{d_claude:.2f}",
            f"{d_oc:.2f}",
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
            "ArquiteturaMCPPrivada",
        ],
        cwd=REPO_ROOT,
    )
    manim_mp4 = next(manim_dir.rglob("ArquiteturaMCPPrivada.mp4"))

    half_f = XFADE_DUR / 2.0
    setup_trim = detect_first_nonwhite_sec(
        Path(rec_paths["setupVid"]), min_trim=float(rec_paths.get("setupReadySec", 0.5))
    )
    claude_trim = detect_first_nonwhite_sec(
        Path(rec_paths["claudeVid"]), min_trim=float(rec_paths.get("claudeReadySec", 0.5))
    )
    oc_trim = detect_first_nonwhite_sec(
        Path(rec_paths["opencodeVid"]), min_trim=float(rec_paths.get("opencodeReadySec", 0.5))
    )
    print(
        f"Trims EP03 (zero branco): setup={setup_trim:.2f}s, "
        f"claude={claude_trim:.2f}s, opencode={oc_trim:.2f}s",
        flush=True,
    )

    norm_parts = []
    part_specs = [
        (Path(rec_paths["setupVid"]), d_setup + half_f, setup_trim),
        (Path(rec_paths["claudeVid"]), d_claude + XFADE_DUR, claude_trim),
        (Path(rec_paths["opencodeVid"]), d_oc + XFADE_DUR, oc_trim),
        (manim_mp4, d_manim + half_f, 0.0),
    ]
    for idx, (src, dur, trim_s) in enumerate(part_specs, start=1):
        dst = work / f"part_{idx:02d}.mp4"
        fit_video_to_dur(src, dst, dur, trim_start=trim_s)
        assert_no_white_frames(dst)
        norm_parts.append(dst)

    srt_path = OUT_DIR / "CoreMiner_AI_EP03_Claude_OpenCode_PTBR.srt"
    vtt_path = OUT_DIR / "CoreMiner_AI_EP03_Claude_OpenCode_PTBR.vtt"
    srt_lines: list[str] = []
    vtt_lines = ["WEBVTT", ""]
    for i, (t0, t1, txt) in enumerate(srt_entries, start=1):
        srt_lines.extend([str(i), f"{fmt_srt_time(t0)} --> {fmt_srt_time(t1)}", txt, ""])
        v0 = fmt_srt_time(t0).replace(",", ".")
        v1 = fmt_srt_time(t1).replace(",", ".")
        vtt_lines.extend([f"{v0} --> {v1}", txt, ""])
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    vtt_path.write_text("\n".join(vtt_lines), encoding="utf-8")

    sub_dir = HERE / "ep03_claude_opencode" / "subtitles"
    sub_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(srt_path, sub_dir / srt_path.name)
    shutil.copy2(vtt_path, sub_dir / vtt_path.name)

    off1 = d_setup - half_f
    off2 = d_setup + d_claude - half_f
    off3 = d_setup + d_claude + d_oc - half_f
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
    final_mp4 = OUT_DIR / "CoreMiner_AI_EP03_Claude_OpenCode_PTBR.mp4"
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
    sheet_png = OUT_DIR / "contact_sheet_ep03.png"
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
