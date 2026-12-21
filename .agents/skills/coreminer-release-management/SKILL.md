---
name: coreminer-release-management
description: >-
  [INTERNAL DEV SKILL] Guides CoreMiner-Sim release preparation, version
  synchronization, Windows installer smoke verification, SBOM/license gate
  checks, and GitHub Release hygiene. Use when preparing a new release tag or
  verifying release readiness.
---

# CoreMiner Release Management (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de gestão de releases (não distribuir a usuários finais).

## Portões Obrigatórios Pré-Release

1. **Verificação de Licenciamento (`docs/licensing/RELEASE-GATES.md`):**
   - Confirmar se a transição `AGPL-3.0-only` + licença comercial ainda está `BLOCKED FOR RELEASE` ou formalmente liberada pelo mantenedor;
   - **Nunca publicar `v0.3.0` (já lançada sob MIT) com `LICENSE` AGPL** — qualquer release candidata AGPL deve usar nova versão (ex.: `v0.4.0`) aprovada pelo mantenedor;
   - Verificar `docs/licensing/dependencies-python.csv`, `EVIDENCE-REVIEW.md` e `scripts/third_party_licenses.py`.
2. **Sincronização de Versão:** alinhar `pyproject.toml`, `web/package.json`, `installer/coreminer.iss` e documentação/mídia.
3. **CI e Smoke Windows:** confirmar `ci.yml` 100% verde (`core`, `web`, `windows-package` com `scripts/smoke_exe.py`).
4. **Pendência Corporativa:** registrar status de assinatura digital (*Code Signing*) do `CoreMinerSim-Setup-<versão>.exe`.
5. **Aprovação explícita:** nunca criar tag `v*` nem fazer push de release sem autorização expressa do mantenedor.
