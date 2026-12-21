---
status: proposal
effective_date: 2026-12-20
approval_required: Ricardo Olympio de Freitas
activated: false
---

# Proposta de Ruleset para Proteção da Branch `main` (`GOV-R01`)

> **AVISO:** Esta é uma **proposta de configuração para aprovação do mantenedor**. Nenhuma regra foi ativada automaticamente no GitHub sem autorização prévia de Ricardo Olympio de Freitas.

---

## 1. Diagnóstico Atual

Na auditoria de 2026-12-20 (`gh api repos/rolympio/CoreMiner-Sim/branches/main/protection` e `rulesets`), verificou-se que a branch `main` possui:
- **Branch protection:** DESATIVADA (`HTTP 404`)
- **Repository Rulesets:** `[]` (nenhum ativo)

Além disso, conforme observado na revisão do Gate 0 (Issue #52, `comment 7885805285`), o projeto opera atualmente sob uma **única conta autenticada GitHub (`rolympio`)**. No GitHub, o autor de um Pull Request **não pode aprovar formalmente o próprio Pull Request** (`required_approving_review_count >= 1` causaria deadlock se não houver uma segunda conta revisora distinta).

---

## 2. Estratégia em Duas Etapas (Sem Deadlock)

### Etapa A — Ativação Imediata (Conta Única `rolympio`)
Protege a `main` contra acidentes, force push, exclusão e código sem CI, mantendo `required_approving_review_count: 0` enquanto houver apenas a conta `rolympio`:

- **Exigir Pull Request antes do merge** (impede `git push origin main` direto).
- **Exigir 4 status checks obrigatórios passando no último commit (`strict_required_status_checks_policy: true`):**
  - `core`
  - `inventory`
  - `web`
  - `windows-package`
- **Bloquear `force push`** (`non_fast_forward`).
- **Bloquear exclusão da branch `main`** (`deletion`).
- **Exigir resolução de conversas abertas no PR** (`required_review_thread_resolution: true`).
- **Bypass:** apenas `Repository Admin` (Ricardo) em emergências auditáveis.

### Etapa B — Após Criação de Identidade Revisora Distinta (Recomendada)
Criar uma segunda conta GitHub dedicada ou GitHub App para revisão independente (ex.: `coreminer-reviewer` ou conta separada do consultor/revisor humano) e então elevar:
- `required_approving_review_count: 1`
- `dismiss_stale_reviews_on_push: true`
- `require_code_owner_review: true` combinado com `.github/CODEOWNERS` para caminhos críticos:
  - `/src/coreminer/solver/`
  - `/src/coreminer/equipments/`
  - `/src/coreminer/calibration.py`
  - `/src/coreminer/design/`
  - `/src/coreminer/mcp_server.py`
  - `/src/coreminer/api.py`
  - `/src/coreminer/user_models.py`
  - `/LICENSE`, `/LICENSING.md`, `/docs/licensing/`

---

## 3. Payload JSON Pronto para Revisão (Etapa A — GitHub Repository Rulesets API)

```json
{
  "name": "protect-main-coreminer",
  "target": "branch",
  "enforcement": "active",
  "bypass_actors": [
    {
      "actor_id": 5,
      "actor_type": "RepositoryRole",
      "bypass_mode": "pull_request"
    }
  ],
  "conditions": {
    "ref_name": {
      "include": ["refs/heads/main"],
      "exclude": []
    }
  },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": 0,
        "dismiss_stale_reviews_on_push": true,
        "require_code_owner_review": false,
        "require_last_push_approval": false,
        "required_review_thread_resolution": true
      }
    },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": true,
        "required_status_checks": [
          { "context": "core" },
          { "context": "inventory" },
          { "context": "web" },
          { "context": "windows-package" }
        ]
      }
    }
  ]
}
```

### Comando de Ativação (Executar Somente Após Autorização Explícita de Ricardo)

```bash
gh api --method POST repos/rolympio/CoreMiner-Sim/rulesets --input ruleset-main-etapa-a.json
```
