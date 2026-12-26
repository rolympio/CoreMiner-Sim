# Treatment — EP01: Da Planilha Desorganizada ao Solver Oficial (`CoreMiner AI Integration`)

**Ferramentas:** Lemo-Opuscar (`ep01_lemo_tutorial/`) + Manim 0.22 (`manim_scenes/ep01_math_scenes.py`)  
**Formato:** 1920×1080, 30 fps, PT-BR (**ElevenLabs `eleven_v4`**, voz `Scheila`, pausas naturais), legendas queimadas + `.srt`/`.vtt`, master `-14 LUFS`.

## 1. Três Estruturas Candidatas & Escolha
1. *Lista de recursos (API → CLI → MCP → Skills):* descartada — ritmo burocrático sem conflito real.
2. *Antes/Depois industrial fictício:* descartada — risco de parecer validação de planta inexistente.
3. **Jornada de um dado real sintético (ESCOLHIDA):** abre no caos de uma planilha fora do padrão com armadilha de segurança (`Underflow!D16`) → mostra a arquitetura limpa (IA interpreta, MCP liga, CoreMiner calcula) → mergulha no rigor matemático com Manim (curva `P80` + rejeição `NON_MONOTONIC_PASSING` + convergência Wegstein em 12 iterações) → fecha na exportação Excel segura + disclaimer científico.

## 2. Logline & Arco
- **Logline:** Como transformar uma planilha mineral desorganizada em uma simulação cientificamente rastreável sem jamais deixar a IA inventar números.
- **Arco:** Caos e risco na planilha (Ato 1 — Lemo) → Separação de papéis IA/MCP/Solver (Ato 2 — Lemo) → Prova matemática na curva `P80` e rejeição física (Ato 3 — Manim) → Convergência de reciclo Wegstein em 12 iterações (Ato 4 — Manim) → Comando reprodutível, exportação `.xlsx` e limite científico honesto (Ato 5 — Lemo).

## 3. Lista de Cenas e Mapa de Áudio
| Ato | Motor | Conteúdo Visual | Foley / Áudio |
|---|---|---|---|
| **01 — Gancho: Planilha & Segurança** | Lemo-Opuscar (Canvas 2D) | Planilha sintética fora do padrão desliza em guia pontilhada; célula `Underflow!D16` acende alerta `#ff6b6b` e máscara `[OCULTO]`; passo `01` em azul `#4c9be0`. | Clique mecânico suave + pulso de alerta contido em `D16` + cama ambiente limpa. |
| **02 — Arquitetura em 3 Camadas** | Lemo-Opuscar (Canvas 2D) | Três blocos técnicos isométricos: `IA (Interpreta)` → `MCP 2025-03-26 (13 Tools)` → `CoreMiner Solver (55 Modelos)` + carimbo `✓ Confirmação Humana`. | Três notas ascendentes suaves no encaixe das camadas + clique de confirmação. |
| **03 — Curva PSD & Bloqueio Físico** | Manim 0.22 (Vetorial) | Gráfico logarítmico `32–500 µm`: curvas reais `Feed (P80 = 206,94 µm)` e `Overflow (P80 = 106,67 µm)`; ponto inválido `48% → 55%` dispara carimbo `NON_MONOTONIC_PASSING`. | Narração clara + breve silêncio antes do alerta de rejeição física. |
| **04 — Reciclo & Wegstein (12 iter)** | Manim 0.22 (Vetorial) | Circuito fechado Moinho de Bolas + Hidrociclone Plitt + curva de resíduo caindo até `2,21e-9 t/h` em `12` iterações (`5` correntes). | Narração + tom harmônico de convergência no 12º passo. |
| **05 — Reprodutibilidade & Limite Científico** | Lemo-Opuscar (Canvas 2D) | Terminal limpo (`uv run coreminer simulate`), saída `resultado_coreminer.xlsx` (protegida contra Formula Injection) e faixa permanente de aviso científico honesto. | Silêncio curto + chime final suave. |
