"""Construtor reproduzível do EP02 (Telas Reais dos Aplicativos + Lemo-Opuscar + Manim 0.22+).

Uso:
    uv run --no-sync python academy/videos/build_ep02_real_screens.py

Grava ao vivo:
  1. Tela real do CoreMiner-Sim v0.4.0 Web UI (Playwright com cursor visível e cliques reais)
  2. Tela real do Suplemento Excel HTTPS (Testar conexão + Simular circuito oficial ao vivo)
  3. Saídas reais de terminal (coreminer --version, Claude Code, OpenCode, verify_mcp_connection)
  4. Fechamento matemático Manim (ConvergenciaWegstein + aviso científico obrigatório)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.request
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
RECORDER_MJS = HERE / "ep02_real_screens" / "record_real_screens.mjs"
MANIM_SCRIPT = HERE / "manim_scenes" / "ep01_math_scenes.py"

FPS = 30
XFADE_DUR = 0.40

SEGMENTS = [
    {
        "id": "01_web_v040",
        "tts": (
            "Aqui estamos na tela real do CoreMiner-Sim, versão zero ponto quatro. "
            "Ao clicar em Simular... o solver oficial resolve o circuito fechado de moagem e "
            "hidrociclone em tempo real — exibindo correntes, P oitenta e a nova área de "
            "síntese de concentração."
        ),
        "subtitles": [
            (0.0, 0.48, "Tela real do CoreMiner-Sim v0.4.0: clique ao vivo em Simular."),
            (0.48, 1.0, "Resultados reais de correntes, P80 e nova área de síntese."),
        ],
    },
    {
        "id": "02_excel_addin",
        "tts": (
            "Agora veja a tela real do painel lateral para Excel, rodando em HTTPS local. "
            "Ao clicar em Testar conexão... ele confirma a versão zero ponto quatro "
            "e as quinze ferramentas MCP. "
            "Em seguida, executa o circuito oficial diretamente no solver — "
            "sem nenhuma equação em JavaScript."
        ),
        "subtitles": [
            (0.0, 0.48, "Painel Excel Add-in HTTPS (prévia local): v0.4.0 e 15 ferramentas MCP."),
            (0.48, 1.0, "Simulação oficial ao vivo (P80 = 106,67 um, zero equações em JS)."),
        ],
    },
    {
        "id": "03_terminal_real",
        "tts": (
            "No terminal real desta máquina, vemos as saídas autênticas da linha de comando... "
            "a conexão MCP ativa no Claude Code e no OpenCode... "
            "e a paridade exata de zero micrômetro entre os transportes stdio e HTTP."
        ),
        "subtitles": [
            (
                0.0,
                0.50,
                "Saídas reais: CLI v0.4.0, Claude Code (Connected) e OpenCode (connected).",
            ),
            (0.50, 1.0, "Paridade oficial MCP stdio == HTTP comprovada (diferença 0,0 um)."),
        ],
    },
    {
        "id": "04_manim_close",
        "tts": (
            "Por trás de todas essas interfaces existe um único solver oficial de Wegstein, "
            "convergindo em doze iterações com resíduo global de dois vírgula dois vezes "
            "dez elevado a menos nove toneladas por hora. "
            "CoreMiner-Sim — simulação científica conectada ao seu agente de IA."
        ),
        "subtitles": [
            (0.0, 0.52, "Um único solver oficial (Wegstein, 12 iterações, 2,21e-9 t/h) em tudo."),
            (0.52, 1.0, "CoreMiner-Sim v0.4.0 — simulação científica conectada à sua IA."),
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


def url_ok(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=2) as r:  # noqa: S310
            return r.status == 200
    except Exception:
        return False


def synthesize_voice(seg_id: str, text: str, work: Path) -> tuple[Path, float]:
    return synthesize_elevenlabs_v4(seg_id, text, work, TTS_CACHE)


def detect_first_nonwhite_sec(src: Path, min_trim: float = 0.0) -> float:
    """Detecta automaticamente o fim de qualquer tela branca inicial (about:blank / loading)."""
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
    n_frames = len(raw) // frame_size
    for idx in range(n_frames):
        chunk = raw[idx * frame_size : (idx + 1) * frame_size]
        mean_luma = sum(chunk) / frame_size
        if mean_luma < 210.0:
            detected = idx / 10.0 + 0.25
            return max(min_trim, detected)
    return min_trim


def assert_no_white_frames(video_path: Path, max_luma: float = 220.0) -> None:
    """Garante automaticamente que nenhum frame branco escapou no vídeo final."""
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
    n_frames = len(raw) // frame_size
    bad = []
    for idx in range(n_frames):
        chunk = raw[idx * frame_size : (idx + 1) * frame_size]
        mean_luma = sum(chunk) / frame_size
        if mean_luma > max_luma:
            bad.append((round(idx / 4.0, 2), round(mean_luma, 1)))
    if bad:
        raise RuntimeError(f"Frames brancos detectados em {video_path.name}: {bad[:8]}")


def fit_video_to_dur(src: Path, dst: Path, target_dur: float, trim_start: float = 0.0) -> None:
    raw_dur = max(0.1, probe_duration(src) - trim_start)
    if raw_dur < target_dur:
        pad = target_dur - raw_dur
        vf = (
            f"tpad=stop_mode=clone:stop_duration={pad:.3f},"
            f"fps={FPS},scale=1920:1080:flags=lanczos,setsar=1"
        )
    else:
        vf = f"fps={FPS},scale=1920:1080:flags=lanczos,setsar=1"
    cmd = ["ffmpeg", "-y", "-v", "error"]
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
    mix_script = work / "mix_ep02.py"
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
    0.014 * np.sin(2 * np.pi * 220.0 * t)
    + 0.010 * np.sin(2 * np.pi * 329.63 * t)
    + 0.008 * np.sin(2 * np.pi * 440.0 * t)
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
        chime = 0.08 * np.sin(2 * np.pi * (523.25 + idx * 55.0) * ht) * np.exp(-ht * 25.0)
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
print("MIX_EP02_OK", round(total_dur, 2))
""",
        encoding="utf-8",
    )
    run([str(LEMO_PYTHON), str(mix_script)])
    return mixed_wav


def main() -> None:
    if not LEMO_PYTHON.exists():
        raise SystemExit(f"Ambiente Lemo-Opuscar não encontrado em {LEMO_PYTHON}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    work = OUT_DIR / "_work_ep02"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    # Sobe Vite dev em :5173 somente durante a gravação se ainda não estiver ativo
    vite_proc: subprocess.Popen[bytes] | None = None
    if not url_ok("http://127.0.0.1:5173/"):
        npm_bin = shutil.which("npm") or "npm"
        vite_proc = subprocess.Popen(  # noqa: S603
            [npm_bin, "run", "dev", "--prefix", "web", "--", "--strictPort"],
            cwd=REPO_ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(40):
            if url_ok("http://127.0.0.1:5173/"):
                break
            time.sleep(0.4)
        else:
            vite_proc.terminate()
            raise RuntimeError("Frontend Vite não iniciou em http://127.0.0.1:5173/")

    try:
        voice_wavs: list[tuple[Path, float]] = []
        srt_entries: list[tuple[float, float, str]] = []
        cursor = 0.0
        for seg in SEGMENTS:
            wav, dur = synthesize_voice(seg["id"], seg["tts"], work)
            voice_wavs.append((wav, dur))
            for rel_a, rel_b, line in seg["subtitles"]:
                span = max(2.0, dur - 0.35)
                t0 = cursor + rel_a * span
                t1 = cursor + rel_b * span - 0.06
                srt_entries.append((t0, max(t0 + 1.5, t1), line))
            cursor += dur

        d_web, d_excel, d_term, d_manim = [d for _, d in voice_wavs]

        # Grava as 3 telas reais via Playwright (Lemo-Opuscar playwright-core)
        node_bin = shutil.which("node") or "node"
        rec_out = subprocess.check_output(  # noqa: S603
            [
                node_bin,
                str(RECORDER_MJS),
                str(work),
                f"{d_web:.2f}",
                f"{d_excel:.2f}",
                f"{d_term:.2f}",
            ],
            cwd=REPO_ROOT,
            text=True,
        ).strip()
        rec_paths = json.loads(rec_out.splitlines()[-1])

        # Renderiza cena Manim 0.22+ para o Ato 4
        manim_dir = work / "manim_media"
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
                str(manim_dir),
                str(MANIM_SCRIPT),
                "ConvergenciaWegstein",
            ],
            cwd=REPO_ROOT,
        )
        manim_mp4 = next(manim_dir.rglob("ConvergenciaWegstein.mp4"))

        # Normaliza todos os 4 blocos para 1920x1080 30 fps removendo 100% da tela branca inicial
        half_f = XFADE_DUR / 2.0
        web_trim = detect_first_nonwhite_sec(
            Path(rec_paths["webVid"]), min_trim=float(rec_paths.get("webReadySec", 1.1))
        )
        excel_trim = detect_first_nonwhite_sec(
            Path(rec_paths["excelVid"]), min_trim=float(rec_paths.get("excelReadySec", 1.4))
        )
        term_trim = detect_first_nonwhite_sec(
            Path(rec_paths["termVid"]), min_trim=float(rec_paths.get("termReadySec", 0.8))
        )
        print(
            f"Trims detectados (zero branco): web={web_trim:.2f}s, "
            f"excel={excel_trim:.2f}s, term={term_trim:.2f}s",
            flush=True,
        )

        norm_parts = []
        part_specs = [
            (Path(rec_paths["webVid"]), d_web + half_f, web_trim),
            (Path(rec_paths["excelVid"]), d_excel + XFADE_DUR, excel_trim),
            (Path(rec_paths["termVid"]), d_term + XFADE_DUR, term_trim),
            (manim_mp4, d_manim + half_f, 0.0),
        ]
        for idx, (src, dur, trim_s) in enumerate(part_specs, start=1):
            dst = work / f"part_{idx:02d}.mp4"
            fit_video_to_dur(src, dst, dur, trim_start=trim_s)
            assert_no_white_frames(dst)
            norm_parts.append(dst)

        # Exporta legendas .srt e .vtt
        srt_path = OUT_DIR / "CoreMiner_AI_EP02_Telas_Reais_PTBR.srt"
        vtt_path = OUT_DIR / "CoreMiner_AI_EP02_Telas_Reais_PTBR.vtt"
        srt_lines = []
        vtt_lines = ["WEBVTT", ""]
        for i, (t0, t1, txt) in enumerate(srt_entries, start=1):
            srt_lines.extend([str(i), f"{fmt_srt_time(t0)} --> {fmt_srt_time(t1)}", txt, ""])
            v0 = fmt_srt_time(t0).replace(",", ".")
            v1 = fmt_srt_time(t1).replace(",", ".")
            vtt_lines.extend([f"{v0} --> {v1}", txt, ""])
        srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
        vtt_path.write_text("\n".join(vtt_lines), encoding="utf-8")

        # Une os 4 blocos com transição suave (crossfade de 0,40s centralizada na troca de cena)
        off1 = d_web - half_f
        off2 = d_web + d_excel - half_f
        off3 = d_web + d_excel + d_term - half_f
        xfade_filter = (
            f"[0:v][1:v]xfade=transition=fade:duration={XFADE_DUR:.2f}:offset={off1:.3f}[v01];"
            f"[v01][2:v]xfade=transition=fade:duration={XFADE_DUR:.2f}:offset={off2:.3f}[v012];"
            f"[v012][3:v]xfade=transition=fade:duration={XFADE_DUR:.2f}:offset={off3:.3f},format=yuv420p[vout]"
        )
        concat_mp4 = work / "concat_silent.mp4"
        run(
            [
                "ffmpeg",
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
        final_mp4 = OUT_DIR / "CoreMiner_AI_EP02_Telas_Reais_PTBR.mp4"
        srt_escaped = srt_path.as_posix().replace(":", r"\:")
        sub_style = (
            "FontName=Segoe UI,FontSize=13,PrimaryColour=&H00EAE8E6,"
            "BackColour=&HB41E2022,BorderStyle=3,Outline=1,Shadow=0,"
            "Alignment=2,MarginV=12,MarginL=40,MarginR=40"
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

        assert_no_white_frames(final_mp4)
        total_final = probe_duration(final_mp4)
        sheet_png = OUT_DIR / "contact_sheet_ep02.png"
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
            "voice": (
                f"ElevenLabs {os.environ.get('COREMINER_ELEVEN_MODEL_ID', DEFAULT_MODEL_ID)} "
                f"({os.environ.get('COREMINER_ELEVEN_VOICE_ID', DEFAULT_VOICE_ID)})"
            ),
            "real_screens": [
                "CoreMiner-Sim v0.4.0 Web UI (live)",
                "Excel Add-in HTTPS Task Pane (live)",
                "CLI v0.4.0 + Claude Code + OpenCode (live stdout)",
            ],
        }
        print(json.dumps(meta, indent=2, ensure_ascii=False))
    finally:
        if vite_proc is not None:
            vite_proc.terminate()
            vite_proc.wait(timeout=5)


if __name__ == "__main__":
    main()
