---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Histórico Verificado de Desenvolvimento do CoreMiner-Sim

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532` (164 commits locais em `main` até `53c003c` + 4 PRs de licenciamento até `6469e75`)  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `git log`, `git tag`, `git branch -a`, `gh release list`, `gh pr list --state merged`, `gh issue list --state all`, `CLAUDE.md`, `docs/CCDS_PROGRESS.md`.

---

## 1. Marcos e Releases Verificados

| Data | Marco / Tag / PR | Entregas Comprovadas |
|---|---|---|
| Protótipo inicial | Tag `flutter-prototype-v0.1.0` | Protótipo anterior em Flutter (substituído pela arquitetura Python + React/TS). |
| 2026-12-07 a 2026-12-08 | Etapas **M0–M10** (`feat/m1-core-model` … `feat/m10-pelotamento`, `feat/minerio-de-ferro`) | Núcleo `SizeGrid`/`Stream`/`Equipment`, solver Wegstein, API FastAPI, editor React Flow, pacote Windows PyInstaller, exportação/importação CSV/Excel, desfazer/cenários/medições, calibração Plitt, beneficiamento de minério de ferro, pelotamento a frio e modelos do usuário (`modelos/`). Encerramento da autonomia automática na M10 (`CLAUDE.md`). |
| 2026-12-08 | Auditoria inicial (`docs/auditoria/2026-12-08-verificacao.md`) | Verificação científica inicial; identificação das pendências P-001..P-004 (validação industrial P-004 mantida em aberto). |
| 2026-12-11 | **Quick Wins QW-01 a QW-08** (Issues #20–#27 fechadas; PR #35) | Correção de $\rho_s$ e alertas hidráulicos no Plitt; calibração de `CycloneBattery` com F4; rastreabilidade na exportação (versão/SHA-256); química parcial e erros `format_version`; redimensionamento seguro de malha/espécies; Wegstein `rtol` + gráfico de convergência; rótulos de correntes no canvas e seletor PSD; alertas de flotação/moinho vertical e hot-reload de modelos do usuário. |
| 2026-12-11 | **PR #36 — Biblioteca R. P. King / MODSIM** (`feat/modsim-king-models`) | Adição de **31 equipamentos** clássicos (Herbst-Fuerstenau, Austin, RodMill, SAG, britadores CSS/Mandíbula/Giratório, HPGR 2 zonas, Plitt por espécie, Karra/Kinetic/Rogers/Ideal screens, Elutriator, DMC/Drum/WOC/BaumJig/Mesa/Espiral 3P/Cone Reichert/Knelson, LIMS/WHIMS, Klimpel/King flotação, DewateringScreen, Kynch, Filter, SlurryPump) + benchmarks Cap. 10 (`test_ch10_benchmarks.py`), elevando o catálogo para **55 equipamentos nativos**. |
| 2026-12-13 | **Release `v0.1.0`** | Primeira release pública com instalador Windows (`CoreMinerSim-Setup-0.1.0.exe`) sob licença MIT. Publicação inicial dos vídeos no YouTube. |
| 2026-12-14 | **PR #37–#38 — Release `v0.2.0`** (`feat/importacao-excel`) | Planilha-modelo `.xlsx` com aba `_meta` e tela de conferência `ImportDialog` (Etapa 1 da importação Excel). |
| 2026-12-14 | **PR #39–#41 — Release `v0.3.0`** (`feat/minha-planilha`, `release/v0.3.0`) | Assistente *Minha planilha* (`mapping.py` + `MappingDialog.tsx`, Etapa 2 da importação Excel), versionamento das fontes da Central de Ajuda e Aula 14. Última GitHub Release publicada (`Latest`). |
| 2026-12-14 | **PR #42–#45** (`feat/aulas-en-es`) | Link YouTube no README, troca do exercício da Aula 08 e suporte multilíngue `CM_LANG=en\|es` com roteiros e mídia para todas as 14 aulas (PT/EN/ES). |
| 2026-12-14 a 2026-12-16 | **Commit `4a5b001` — CCDS Etapa 1** (`feature/circuit-design-studio`) | Módulo `src/coreminer/design/` (10 arquivos), endpoint `POST /api/design/grinding`, aba React `Circuit Design & Optimization` (`DesignStudio.tsx`), 5 métodos de busca global, diagnóstico estruturado, origens A–E, memória de cálculo auditável e 12 novos arquivos de teste. |
| 2026-12-19 | **PRs #46–#49 — Transição de Licenciamento** (`6469e75`) | Preparação de transição candidata para **AGPL-3.0-only + licença comercial alternativa**, políticas bilíngues (`LICENSING.md`, `COMMERCIAL-LICENSING.md`, `CLA.md`, `TRADEMARK-POLICY.md`), workflow `licensing-evidence.yml` e `docs/licensing/RELEASE-GATES.md` (estado `BLOCKED FOR RELEASE`). |
| 2026-12-20 | **Fase Zero (`docs/fase0-imersao-cientifica`)** | Imersão científica e computacional completa, comitê multidisciplinar de 12 especialidades, execução real da suíte e simulações, criação da base permanente `docs/knowledge/`, regras permanentes e ecossistema de Agent Skills. |

---

## 2. Estado de Branches e Worktrees na Auditoria (2026-12-20)

- **Branch principal remota (`origin/main`):** `6469e7500d944b3b1507787ca72f975587e79532`
- **Branch local `main` (preservada sem alteração):** `53c003c5304933ae936ded46c7b9b8f98b3ed7dc`
- **Branch de trabalho da Fase Zero:** `docs/fase0-imersao-cientifica` (criada a partir de `origin/main`)
- **Worktree secundário existente:** `D:/Projetos/worktrees/book-c9b92be` (`c9b92be`, detached HEAD — preservado)
- **Branches remotas notáveis:** `origin/feature/official-brand-identity` (em `6469e75`), `origin/gh-pages` (Central de Ajuda), `origin/release/v0.3.0`, além de branches históricas de feature já integradas.
- **Issues e PRs abertos no GitHub:** `0` issues abertas, `0` PRs abertos em 2026-12-20.
