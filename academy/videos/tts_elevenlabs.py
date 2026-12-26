"""Narração compartilhada ElevenLabs v4 com cache SHA-256 para evitar reuso de créditos."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path

DEFAULT_MODEL_ID = "eleven_v4"
# Voz oficial já utilizada na Central de Ajuda do CoreMiner-Sim: Scheila (PT-BR, calma e clara)
DEFAULT_VOICE_ID = "cyD08lEy76q03ER1jZ7y"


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


def synthesize_elevenlabs_v4(
    seg_id: str,
    text: str,
    work: Path,
    cache_dir: Path,
    *,
    lead_pause_s: float = 0.35,
    trail_pause_s: float = 1.05,
) -> tuple[Path, float]:
    """Gera áudio natural PT-BR usando ElevenLabs v4 com pausas confortáveis e cache local."""
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "ELEVENLABS_API_KEY não definida no ambiente. Configure a chave para sintetizar com "
            "ElevenLabs v4."
        )

    model_id = os.environ.get("COREMINER_ELEVEN_MODEL_ID", DEFAULT_MODEL_ID)
    voice_id = os.environ.get("COREMINER_ELEVEN_VOICE_ID", DEFAULT_VOICE_ID)

    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(f"{model_id}|{voice_id}|{text}".encode()).hexdigest()[:16]
    cached_mp3 = cache_dir / f"{seg_id}_{model_id}_{digest}.mp3"

    if not cached_mp3.exists():
        payload = json.dumps(
            {
                "text": text,
                "model_id": model_id,
                "language_code": "pt",
                "voice_settings": {
                    "stability": 0.58,
                    "similarity_boost": 0.78,
                    "style": 0.12,
                    "use_speaker_boost": True,
                },
            }
        ).encode("utf-8")
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128"
        req = urllib.request.Request(
            url,
            data=payload,
            method="POST",
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
        )
        print(f"+ ElevenLabs {model_id} ({voice_id}) -> {cached_mp3.name}", flush=True)
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
            cached_mp3.write_bytes(resp.read())
    else:
        print(f"+ ElevenLabs cache hit -> {cached_mp3.name}", flush=True)

    wav_path = work / f"{seg_id}.wav"
    lead_ms = round(lead_pause_s * 1000)
    # Adiciona respiro natural no início e no fim de cada ato para ritmo didático sem correria
    af = f"adelay={lead_ms}|{lead_ms},apad=pad_dur={trail_pause_s:.2f}"
    ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
    subprocess.run(  # noqa: S603
        [
            ffmpeg_bin,
            "-y",
            "-v",
            "error",
            "-i",
            str(cached_mp3),
            "-ar",
            "48000",
            "-ac",
            "2",
            "-af",
            af,
            str(wav_path),
        ],
        check=True,
    )
    return wav_path, probe_duration(wav_path)
