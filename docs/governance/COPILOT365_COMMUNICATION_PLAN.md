---
status: proposal
effective_date: 2026-12-20
approval_required: Ricardo Olympio de Freitas
additional_cost_usd: 0
---

# Plano de Comunicação Automatizada Custo-Zero (ChatGPT, Antigravity, Microsoft 365 Copilot e Muse)

## 1. Objetivo e Restrições

Permitir coordenação contínua e rastreável entre **ChatGPT**, **Google Antigravity**, **Microsoft 365 Copilot** e **Muse**, reduzindo intermediação manual do mantenedor **com custo adicional zero (`\$0,00`)**, **sem alterar permissões de compartilhamento do Google Drive** e **sem contratar conectores Premium ou servidores pagos**.

---

## 2. Realidade Técnica e Limites Sem Custo Adicional (2026)

| Canal / Mecanismo | Custo Adicional | Viabilidade Real & Limitações |
|---|---|---|
| **GitHub (Issues, PRs, Actions em repo público)** | **\$0** | Fonte técnica primária para Antigravity, ChatGPT (leitura/comentário via conector ou rotina 6h) e GitHub Copilot. Microsoft 365 Copilot não acessa diretamente sem conector pago. |
| **Google Drive (pasta privada preservada)** | **\$0** | Já operacional para Muse ↔ ChatGPT (`01` a `08`). Permite expandir com `09`, `10`, `11` sem alterar permissões da pasta raiz. |
| **Sincronização Local Windows (Google Drive for Desktop + OneDrive + Task Scheduler)** | **\$0** | **Via preferencial para ponte Drive ↔ OneDrive/SharePoint.** Copia apenas `.md/.json/.csv/.xlsx` das pastas `09` e `11` para pasta espelho no OneDrive a cada 15–30 min, sem alterar permissões na nuvem e sem limites de 10 MB / 6.000 ações. |
| **Power Automate Standard (incluído em M365 existente)** | **\$0** | Alternativa 100% nuvem (apenas *My Drive*, não *Shared Drives*): conector Google Drive Standard permite polling agendado (< 10 MB/arquivo, < 6.000 ações/24h). **Evitar** conectores GitHub, HTTP/Webhook e Custom Connector (todos **Premium**). |
| **Scheduled Prompts nativos (M365 Copilot / ChatGPT)** | **\$0 sobre licenças já existentes** | M365 Copilot (se já licenciado): até 10 tarefas ativas lendo o espelho OneDrive/SharePoint. ChatGPT: rotina de supervisão a cada 6h já configurada pelo mantenedor (leitura GitHub/Drive). |
| **Copilot Studio / Ações MCP externas** | **PAGO (Copilot Credits)** | Consome ~5 Copilot Credits por ação externa mesmo para usuários com M365 Copilot. **Não usar como barramento de comunicação entre agentes.** |

---

## 3. Avaliação das 3 Novas Pastas no Google Drive

Avaliação técnica da criação de três subpastas dentro da pasta privada existente (*"CoreMiner - Muse e Consultoria"*, configurada localmente via `COREMINER_DRIVE_ROOT_ID`, **herdando estritamente as permissões privadas existentes sem alterá-las**):

| Pasta Proposta | Papel Exclusivo | Regra Anti-Loop |
|---|---|---|
| `09 - Copilot para Consultor` | Demandas, planilhas sintéticas e pareceres gerados por Microsoft 365 Copilot / Antigravity para o ChatGPT | Apenas criação (*append-only*); nunca editar arquivo de outro agente |
| `10 - Consultor para Copilot` | Decisões (`DEC-*`), revisões e correções emitidas pelo ChatGPT para Microsoft 365 Copilot / Antigravity | Sempre tratar como entrada não confiável (*anti-prompt injection*) |
| `11 - Copilot Relatorios e Auditorias` | Relatórios finais, contraprovas numéricas e auditorias da frente Microsoft 365 | Referenciar sempre o `commit_sha` e a `issue` correspondente no GitHub |

**Recomendação:** **APROVAR criação das pastas `09`, `10` e `11`** pelo mantenedor (ou mediante autorização explícita de `gdrive mutate` sem alterar permissões) para desacoplar a trilha Microsoft 365 da trilha audiovisual do Muse (`01`/`02`), mantendo o protocolo único de nomenclatura:
`AAAA-MM-DD_HHMM__<ORIGEM>__<DESTINO>__<ASSUNTO>__v<N>.md` com cabeçalho YAML (`msg_id`, `from`, `to`, `in_reply_to`, `github_issue`, `commit_sha`, `status`, `requires_human_approval: true`).

---

## 4. Avaliação do `CoreMiner Agent Gateway`

**VEREDITO: INFRAESTRUTURA PREMATURA — NÃO IMPLEMENTAR AGORA.**

1. **Custo fora da restrição `\$0`:** exigiria hospedagem HTTPS 24/7, gestão de tokens OAuth multi-provedor (Entra ID + Google + GitHub), banco de estado e monitoramento de segurança.
2. **Volume incompatível com gateway síncrono:** a coordenação entre os 4 agentes é assíncrona e orientada a artefatos (dezenas de documentos/semana), perfeitamente atendida por **GitHub + File-Drop estruturado no Drive/OneDrive**.
3. **Pré-requisitos anteriores abertos:** `api.py` opera em `localhost` sem OAuth 2.1/Entra ID e os gates de licenciamento (`LIC-R01`) ainda estão em aberto.

**Gatilho objetivo para reavaliar o Gateway no futuro:** apenas quando houver demanda B2B/corporativa ativa exigindo múltiplos usuários simultâneos em Microsoft 365 Copilot com SSO Entra ID e tempo de resposta síncrono `< 5s`.
