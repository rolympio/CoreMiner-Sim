# Estúdio Reprodutível de Vídeos Tutoriais — CoreMiner AI (`Lemo-Opuscar` + `Manim`)

Este diretório contém o pipeline 100% em código (zero geração de vídeo por difusão, zero *stock footage*, custo adicional `\$0`) para produzir os vídeos tutoriais da **CoreMiner AI Academy** combinando:

- **Lemo-Opuscar (`D:\Repos\lemo-opuscar`):** cenas editoriais determinísticas em HTML5 Canvas (`window.render(t)`), renderizadas quadro a quadro via Playwright Chromium (`core/render/video.mjs`), som procedural (`core/audio/sfx.py`) e narração neural PT-BR (`edge-tts` `pt-BR-AntonioNeural`).
- **Manim Community (`0.22+` via `uv run --with manim`):** animações vetoriais matemáticas rigorosas (curvas granulométricas logarítmicas `P80`, rejeição `NON_MONOTONIC_PASSING`, fluxograma de reciclo e curva de convergência Wegstein).
- **FFmpeg:** composição híbrida 1920×1080 a 30 fps, legendas sincronizadas `.srt` e `.vtt` (queimadas + exportadas), masterização de áudio em duas passadas (`loudnorm` a `-14 LUFS`, `TP <= -1 dB`) e folha de contato (*contact sheet*) para inspeção visual de QA (`NC-09`).

## Identidade Visual Oficial Aplicada (`web/src/tokens.css`)
- Fundo principal: `#1e2022` | Superfície: `#282b2e` | Borda: `#55595e`
- Texto principal: `#e6e8ea` | Azul CoreMiner: `#4c9be0`
- Destaque mineral / aviso: `#f0c05e` | Alerta / rejeição: `#ff6b6b`

## Pré-requisitos Locais
- `D:\Repos\lemo-opuscar` instalado com `.venv` (`edge-tts`, `numpy`, `scipy`, `soundfile`) e `node_modules` (`playwright-core`).
- `uv` e `ffmpeg` no `PATH`.
- Variável opcional `LEMO_OPUSCAR_DIR` (padrão: `D:\Repos\lemo-opuscar`).

## Como Reproduzir o Episódio Piloto (`EP01`)

```powershell
# A partir da raiz do repositório CoreMiner-Sim:
uv run --no-sync python academy/videos/build_ep01.py
```

### Saídas geradas localmente em `academy/videos/out/` (ignoradas pelo Git para evitar binários grandes)
- `CoreMiner_AI_EP01_Tutorial_PTBR.mp4` — vídeo tutorial masterizado (1080p, 30 fps, áudio `-14 LUFS`, legendas PT-BR).
- `CoreMiner_AI_EP01_Tutorial_PTBR.srt` e `.vtt` — legendas sincronizadas para YouTube e Central de Ajuda.
- `contact_sheet_ep01.png` — grade de 12 quadros-chave para inspeção visual obrigatória de qualidade.
