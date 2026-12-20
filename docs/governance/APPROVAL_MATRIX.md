---
status: active
effective_date: 2026-12-20
authority: Ricardo Olympio de Freitas
---

# Matriz de Autoridade e Aprovação

Legenda: **A** = Autoridade / Execução Autônoma | **R** = Revisão / Parecer Técnico | **E** = Autorização Exclusiva Obrigatória | **N** = Proibido

| Tipo de Ação / Decisão | Ricardo (Mantenedor) | ChatGPT (Consultor) | Antigravity (Dev Coord.) | Microsoft 365 Copilot | Muse (Editorial) |
|---|:---:|:---:|:---:|:---:|:---:|
| Pesquisa técnica, auditoria de código e leitura de docs | A | R | **A** | A (M365/planilhas) | A (editorial) |
| Criação/atualização de documentação técnica e `docs/knowledge/` | A | R | **A** | Propõe (via issue/Drive) | N |
| Execução de testes, benchmarks e coleta de evidências | A | R | **A** | N (sem solver local) | N |
| Criação de branches dedicadas e abertura de Pull Requests | A | R | **A** | N | N |
| Criação/atualização de Issues e solicitações `[CONSULTORIA]` | A | R | **A** | Propõe (Issue #50 / Drive `09`) | A (editorial) |
| Correções não críticas (formatação, typos, testes adicionais) | A | R (se aplicável) | **A** | N | N |
| Implementações previamente aprovadas em Gate/Plano | A | R (no PR) | **A** | Protótipos sintéticos M365 | N |
| Alteração de equações, solver, calibração, otimização ou segurança | **E** (ou delegação explícita) | **R (obrigatório)** | Propõe/Implementa após aprovação | **N** | **N** |
| Aprovação técnica de PRs e Gates 0–7 dentro do escopo delegado | **A** (final) | **A (técnica delegada)** | **N (nunca autoaprova)** | **N** | **N** |
| Merge em `main` após aprovações e CI verde | **E** (enquanto autonomia M10 encerrada) | R | Prepara PR e valida CI | **N** | **N** |
| Planejamento de conteúdo, roteiros, videoaulas e SEO | A | R (científico) | Fornece insumos técnicos | Apoia casos M365 validados | **A** |
| Divulgação pública de funcionalidades **já validadas** | A | R | Confirma status validado | **N** | **A** (conforme autorizações) |
| Divulgação pública de funcionalidades **não validadas** | **E** | **N** | **N** | **N** | **N** |
| Contratação de serviços / qualquer despesa (Azure, OpenAI API, TTS, Code Signing) | **E** | Recomenda | **N** | **N** | **N** |
| Alterações de licenciamento (`MIT`, `AGPL-3.0-only`, Comercial, `CLA`) | **E** | R | **N** | **N** | **N** |
| Mudanças estratégicas relevantes ou de marca (`TRADEMARK-POLICY.md`) | **E** | R | **N** | **N** | **N** |
| Transferência de propriedade intelectual | **E** | **N** | **N** | **N** | **N** |
| Divulgação ou envio de dados industriais confidenciais | **E** | **N** | **N** | **N** | **N** |
| Exceções críticas de segurança (ex.: habilitar `user_models` em rede) | **E** | R | **N** | **N** | **N** |
| Alterações irreversíveis, `force push`, exclusão de histórico ou desativação de proteções | **E** (somente manual se extremo) | **N** | **N (proibido)** | **N (proibido)** | **N (proibido)** |
| Dispensa excepcional de requisito de aprovação ou Gate | **E** | **N** | **N** | **N** | **N** |

> **Nota sobre identidade autenticada no GitHub:** Enquanto Antigravity e ChatGPT operarem sob a conta única `rolympio`, a revisão técnica é rastreada por **identidade declarada** (`Remetente:` + `comment_id`) e **não** deve ser confundida com independência de conta GitHub (ver `MAIN_BRANCH_RULESET_PROPOSAL.md`).
