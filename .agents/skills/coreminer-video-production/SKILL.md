---
name: coreminer-video-production
description: >-
  [INTERNAL DEV SKILL] Guides scriptwriting, Playwright UI recording, Manim
  scientific animation, multilingual (PT/EN/ES) assembly, and brand compliance
  for CoreMiner-Sim lessons and the future CoreMiner AI Academy. Use when
  producing or updating video lessons, launch assets, or visual materials.
---

# CoreMiner Video Production (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de produção audiovisual e CoreMiner AI Academy (não distribuir a usuários finais).

## Identidade Visual Oficial Obrigatória

- **Paleta de Marca ("Dark Tech Keynote"):** Petróleo `#0B2535`, Verde Mineral `#008C83`, Cobre `#D97732`, Aço `#607482`, Grafite `#18232C`, textos `#EAF1F5`/`#C9D6DF`.
- **Tipografia:** **Inter** (Regular, SemiBold, Bold — SIL OFL 1.1) + monoespaçada para números/código.
- **Slogan:** *"Da ideia ao fluxograma. Do fluxograma à simulação."*

## Princípios do Pipeline "Video-as-Code"

1. **Zero tela simulada/fake:** gravar o aplicativo real via Playwright (`central-de-ajuda/tools/lib.mjs`) com *asserts* numéricos em tela.
2. **Roteiros bilíngues/trilíngues (`CM_LANG=pt|en|es`):** separar `fala` (texto fonético para TTS) de `legenda` (símbolos técnicos `µm`, `d50c`, `%`).
3. **Gráficos científicos:** gerar cenas Manim (`coreminer-launch/12-Fontes-Editaveis/graficos.py`) consumindo JSON real exportado da API CoreMiner.
4. **Qualidade e direitos:** loudness `-14 LUFS`, conferência ASR (`faster-whisper`), validar licença/versão atual (não queimar `"Licença MIT"` ou `"0.1.0"` hardcoded) e conferir direitos comerciais da voz TTS antes de distribuição comercial.
