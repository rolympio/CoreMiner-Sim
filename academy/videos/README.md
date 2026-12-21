# Estúdio Reprodutível de Vídeos Tutoriais — CoreMiner AI (`Lemo-Opuscar` + `Manim`)

Este diretório contém o pipeline 100% em código (zero geração de vídeo por difusão, zero *stock footage*, custo adicional `\$0`) para produzir os vídeos tutoriais da **CoreMiner AI Academy** combinando:

- **Lemo-Opuscar (`D:\Repos\lemo-opuscar`):** cenas editoriais determinísticas em HTML5 Canvas (`window.render(t)`), renderizadas quadro a quadro via Playwright Chromium (`core/render/video.mjs`), som procedural (`core/audio/sfx.py`) e captura de telas reais dos aplicativos.
- **Narração natural (`ElevenLabs eleven_v4`):** síntese de voz expressiva em PT-BR (`tts_elevenlabs.py`, voz oficial `Scheila` — configurável via `COREMINER_ELEVEN_VOICE_ID` — com pausas naturais e cache SHA-256 em `out/_tts_cache/` para não gastar créditos em re-renders).
- **Manim Community (`0.22+` via `uv run --with manim`):** animações vetoriais matemáticas rigorosas (curvas granulométricas logarítmicas `P80`, rejeição `NON_MONOTONIC_PASSING`, fluxograma de reciclo e curva de convergência Wegstein).
- **FFmpeg:** composição híbrida 1920×1080 a 30 fps, legendas sincronizadas `.srt` e `.vtt` (queimadas + exportadas), masterização de áudio em duas passadas (`loudnorm` a `-14 LUFS`, `TP <= -1 dB`) e folha de contato (*contact sheet*) para inspeção visual de QA (`NC-09`).

## Identidade Visual Oficial Aplicada (`web/src/tokens.css`)
- Fundo principal: `#1e2022` | Superfície: `#282b2e` | Borda: `#55595e`
- Texto principal: `#e6e8ea` | Azul CoreMiner: `#4c9be0`
- Destaque mineral / aviso: `#f0c05e` | Alerta / rejeição: `#ff6b6b`

## Pré-requisitos Locais
- `D:\Repos\lemo-opuscar` instalado com `.venv` (`edge-tts`, `numpy`, `scipy`, `soundfile`) e `node_modules` (`playwright-core`).
- `uv` e `ffmpeg` no `PATH`.
- `ELEVENLABS_API_KEY` configurada no ambiente para síntese com `eleven_v4` (chaves nunca são versionadas).

## Regra Obrigatória de Tela Real dos Aplicativos
Todo vídeo tutorial de funcionalidade ou integração com IA **deve mostrar a tela real do aplicativo alvo em operação** (gravada via Playwright Chromium com cursor visível e cliques reais ou captura real do terminal/app), reservando:
- **Tela real (Playwright / captura real):** operação prática do CoreMiner Web `v0.4.0`, Excel Add-in, VS Code, Claude Code, OpenCode, ChatGPT ou Copilot.
- **Lemo-Opuscar:** enquadramento editorial, chamadas de passo, síntese visual e áudio/narração.
- **Manim 0.22+:** explicações matemáticas (curvas `P80`, balanços, convergência Wegstein).

**É proibido** substituir a demonstração prática de um aplicativo por telas fictícias ou resultados simulados.

## Como Reproduzir os Episódios (`EP01` a `EP08`) e Pacote Social

```powershell
# EP01 — Conceitos, Arquitetura 3 Camadas, Curva PSD e Wegstein (Lemo-Opuscar + Manim):
uv run --no-sync python academy/videos/build_ep01.py

# EP02 — Telas Reais dos Aplicativos (CoreMiner Web v0.4.0 + Excel Add-in HTTPS + Terminal Claude/OpenCode + Manim):
# (Requer backend uvicorn em 127.0.0.1:8000 e dev-server HTTPS em localhost:3443)
uv run --no-sync python academy/videos/build_ep02_real_screens.py

# EP03 — Claude Code + OpenCode ao vivo com CoreMiner MCP v0.4.0 (15 ferramentas + CCDS + Manim):
uv run --no-sync python academy/videos/build_ep03_claude_opencode.py

# EP04 — Excel Add-in HTTPS (planilha desorganizada -> inspeção -> Plitt) + Microsoft 365 Copilot (manifestos/OpenAPI/proxy + Manim):
# (Requer backend uvicorn em 127.0.0.1:8000 e dev-server HTTPS em localhost:3443)
uv run --no-sync python academy/videos/build_ep04_excel_copilot.py

# EP05 — VS Code, Cursor, OpenAI Codex e Google Antigravity via MCP + Agent Skills:
uv run --no-sync python academy/videos/build_ep05_ides_codex_antigravity.py

# EP06 — Síntese de Circuitos de Concentração (CCDS v0.4.0) ao vivo na Web UI + MCP:
uv run --no-sync python academy/videos/build_ep06_ccds_synthesis.py

# EP07 — ChatGPT (OpenAPI), DeepSeek (Ollama offline) e Manus (MCP):
uv run --no-sync python academy/videos/build_ep07_chatgpt_deepseek_manus.py

# EP08 — Calibração de Hidrociclone Plitt (F1-F4), Otimização de Moagem e Benchmarks Tier-1:
uv run --no-sync python academy/videos/build_ep08_calibration_optimization.py

# Pacote pronto para YouTube, LinkedIn e Instagram (capas 16:9, Reels/Shorts 9:16 e legendas):
uv run --no-sync python academy/videos/build_social_pack.py
```

### Saídas geradas localmente em `academy/videos/out/` (ignoradas pelo Git para evitar binários grandes)
- `CoreMiner_AI_EP01_Tutorial_PTBR.mp4` — fundamentos, 3 camadas, curva PSD e Wegstein.
- `CoreMiner_AI_EP02_Telas_Reais_PTBR.mp4` — telas reais do CoreMiner Web `v0.4.0`, painel Excel HTTPS e terminal MCP.
- `CoreMiner_AI_EP03_Claude_OpenCode_PTBR.mp4` — tutorial dedicado **Claude Code + OpenCode** ao vivo via MCP stdio.
- `CoreMiner_AI_EP04_Excel_Copilot365_PTBR.mp4` — tutorial dedicado **Excel Add-in + Microsoft 365 Copilot** ao vivo.
- `CoreMiner_AI_EP05_IDEs_Codex_Antigravity_PTBR.mp4` — tutorial dedicado **VS Code, Cursor, Codex e Google Antigravity**.
- `CoreMiner_AI_EP06_Sintese_CCDS_v040_PTBR.mp4` — tutorial dedicado **Síntese de Circuitos de Concentração CCDS v0.4.0**.
- `CoreMiner_AI_EP07_ChatGPT_DeepSeek_Manus_PTBR.mp4` — tutorial dedicado **ChatGPT, DeepSeek (Ollama offline) e Manus**.
- `CoreMiner_AI_EP08_Calibracao_Plitt_Otimizacao_PTBR.mp4` — tutorial dedicado **Calibração Plitt (F1-F4), Otimização e Benchmarks Tier-1**.
- `out/social/` — capas `1280×720`, versões verticais `1080×1920` (Instagram Reels / YouTube Shorts) e textos prontos por rede (`PACOTE_EDITORIAL_PUBLICACAO.md`).
- Legendas sincronizadas `.srt` e `.vtt` (versionadas nas pastas `subtitles/` de cada episódio) e grades `contact_sheet_ep01..08.png` para QA visual obrigatório (`NC-09`).
