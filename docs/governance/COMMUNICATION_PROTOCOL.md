---
status: active
effective_date: 2026-12-20
reference_commit: 37133f8
---

# Protocolo de Comunicação Multi-Agente (GitHub + Google Drive)

## 1. Canais Oficiais e Divisão de Responsabilidade

| Canal | Papel Oficial | Escopo |
|---|---|---|
| **GitHub (`rolympio/CoreMiner-Sim`)** | **Canal técnico primário (fonte de verdade)** | Solicitações de consultoria técnica (`[CONSULTORIA]`), revisões de PR, Gates 0–7, ADRs, bugs, testes e releases. |
| **Google Drive (`1dUP7encbm3pKJLI0qYwxzdhqVID_BMU5`)** | **Canal complementar preservado** | Relatórios extensos, evidências audiovisuais, videoaulas, identidade visual oficial e comunicação editorial Muse ↔ ChatGPT (regida por `PROTOCOLO-COMUNICACAO-DRIVE.md`). |

### Estrutura Preservada do Google Drive (*"CoreMiner - Muse e Consultoria"*)

Não criar pastas redundantes, não alterar permissões e não gerar links públicos:

| Pasta | Drive Folder ID | Uso Autorizado |
|---|---|---|
| `01 - Muse para Consultor` | `1NfyoeBWSNNt5tSJdbt6CtHneCQtmtFQ5` | Mensagens formais `AAAA-MM-DD_HHMM_MUSE_CHATGPT_ASSUNTO_ID.md` |
| `02 - Consultor para Muse` | `1-VPbs8__vxzSv-TgF3IgbyqYa9Yefnno` | Respostas do consultor `AAAA-MM-DD_HHMM_CHATGPT_MUSE_ASSUNTO_ID.md` |
| `03 - Relatorios e Metricas` | `1wy_nfkABNdxJMNbxMGhMsL_19Kx7TTfV` | Relatórios executivos, métricas e CSVs editoriais |
| `04 - Auditoria Cientifica` | `1EcSNkgGFN80RvzCZV7FQ1Olpi6E9RIXf` | Pareceres adversariais e auditorias científicas extensas |
| `05 - Artigos e Benchmarks` | `1WCFXwYDddUL57QLQ4eqKtpc_-V7VGHJT` | Artigos, scripts de replicação e `SCIENTIFIC-BENCHMARK-RUNNER-SPEC.md` |
| `06 - Videos e Identidade Visual` | `1UhX0EPiZr09uwf7Z-k2gerMnKZCrtUdZ` | Vídeos, capas e arte oficial `CoreMiner-identidade-oficial.png` |
| `07 - Decisoes e Aprovacoes` | `1qP4jqWAgx-Yeb_rRS91aMiVvA8ioYvNt` | Decisões formais, roadmaps e `PROTOCOLO-COMUNICACAO-DRIVE.md` |
| `08 - Arquivo Historico` | `1SwmWXhHQj0VsjBTEBlaCO9drKfLULiOW` | Artefatos arquivados/substituídos |

---

## 2. Taxonomia Oficial de Labels no GitHub (16 Labels Ativas)

- **Ciclo de consultoria:** `consultor:solicitacao`, `consultor:aguardando`, `consultor:em-analise`, `consultor:respondido`, `consultor:aprovado`, `consultor:correcoes`, `consultor:bloqueado`.
- **Tipo de revisão:** `consultor:revisao-cientifica`, `consultor:revisao-arquitetural`, `consultor:revisao-seguranca`, `consultor:revisao-release`.
- **Agentes e escalonamento:** `agente:antigravity`, `agente:chatgpt`, `agente:muse`, `mantenedor:decisao`, `prioridade:critica`.

---

## 3. Protocolo de Solicitação ao ChatGPT (Antigravity → Consultor)

> **Atenção operacional:** mencionar "ChatGPT" no GitHub **não** envia notificação automática. Toda solicitação usa issue dedicada por assunto (ou comentário no PR correspondente) para manter histórico auditável e permitir leitura/resposta real pelo consultor (ou encaminhamento pelo mantenedor). **Nunca criar nova issue para continuar discussão já aberta.**

- **Título padrão:** `[CONSULTORIA] <Área> — <Assunto>`
- **ID único obrigatório:** `CONS-AAAA-MM-DD-NNN` (ex.: `CONS-2026-12-20-001`)
- **Labels obrigatórias na abertura:** `consultor:solicitacao`, `consultor:aguardando`, `agente:antigravity`, `agente:chatgpt` + label(s) de revisão (`consultor:revisao-*`) e `prioridade:critica` se bloqueante.
- **Campos obrigatórios no corpo:**
  1. Identificador único da solicitação
  2. Data (horário de Brasília, `America/Sao_Paulo`)
  3. Remetente (`Google Antigravity`)
  4. Destinatário (`ChatGPT`)
  5. Projeto (`CoreMiner-Sim`)
  6. Branch
  7. Commit de referência (SHA completo)
  8. Contexto
  9. Problema
  10. Objetivo
  11. Alternativas consideradas
  12. Solução recomendada pelo Antigravity
  13. Fundamentação técnica
  14. Evidências
  15. Arquivos relevantes
  16. Resultados dos testes
  17. Riscos
  18. Perguntas específicas
  19. Decisão solicitada
  20. Prioridade
  21. Status

---

## 4. Protocolo de Resposta do Consultor (ChatGPT → Antigravity)

A resposta real do ChatGPT é registrada como comentário na mesma issue ou PR, iniciando com **`REVISÃO DO CONSULTOR`** e contendo:
- Identificador da solicitação, Data, Commit analisado, Escopo da revisão, Evidências examinadas;
- Avaliação científica, Avaliação matemática, Avaliação computacional, Avaliação de segurança (quando aplicável);
- Problemas identificados, Correções obrigatórias, Melhorias recomendadas, Critérios de aceitação;
- **Decisão** (exatamente uma de: `APROVADO`, `APROVADO COM RESSALVAS`, `CORREÇÕES OBRIGATÓRIAS`, `REPROVADO`, `AGUARDANDO EVIDÊNCIAS`, `AGUARDANDO DECISÃO DO MANTENEDOR`);
- Limitações da revisão e Próximas ações.

### Mapeamento Automático de Labels após Resposta Real

| Decisão do Consultor | Remover Labels | Aplicar Labels | Ação do Antigravity |
|---|---|---|---|
| `APROVADO` | `consultor:aguardando`, `consultor:em-analise`, `consultor:correcoes` | `consultor:respondido`, `consultor:aprovado` | Registrar em `DECISION_LOG.md` e prosseguir etapa autorizada |
| `APROVADO COM RESSALVAS` | `consultor:aguardando`, `consultor:em-analise` | `consultor:respondido`, `consultor:aprovado` | Registrar ressalvas no backlog/PR e prosseguir respeitando condições |
| `CORREÇÕES OBRIGATÓRIAS` | `consultor:aguardando`, `consultor:em-analise`, `consultor:aprovado` | `consultor:respondido`, `consultor:correcoes` | Executar correções, retestar, atualizar PR/issue e solicitar nova revisão no novo commit |
| `REPROVADO` | `consultor:aguardando`, `consultor:em-analise` | `consultor:respondido`, `consultor:bloqueado` | Bloquear entrega, reprojetar ou escalar para Ricardo (`mantenedor:decisao`) |
| `AGUARDANDO EVIDÊNCIAS` | `consultor:em-analise` | `consultor:respondido`, `consultor:aguardando` | Coletar evidências faltantes e responder na mesma thread |
| `AGUARDANDO DECISÃO DO MANTENEDOR` | `consultor:aguardando`, `consultor:em-analise` | `consultor:respondido`, `mantenedor:decisao`, `consultor:bloqueado` | Escalar imediatamente ao mantenedor sem prosseguir etapa bloqueada |

> **Regra absoluta:** **nunca simular** resposta do ChatGPT. A ausência de resposta mantém o estado `consultor:aguardando` e **não** constitui aprovação.

---

## 5. Prevenção de Loops e Controle de Estado

Controles obrigatórios registrados em `docs/governance/state/processed_messages.json`:
1. **Identificador único (`request_id` / `comment_id`):** toda solicitação e cada comentário processado têm chave única imutável.
2. **Identificação estrita de remetente e destinatário:** o Antigravity **nunca** responde automaticamente a comentários gerados por ele mesmo (`sender == "antigravity"`).
3. **Deduplicação e versionamento por commit:** reprocessamentos do mesmo `comment_id` ou mesmo `(request_id, commit_sha)` são descartados como no-op.
4. **Máquina de estados estrita:** transições inválidas (ex.: `APROVADO → APROVADO` sem novo commit) são ignoradas sem gerar comentários vazios de confirmação.
5. **Limite de tentativas (`max_rounds = 3`):** se um mesmo item retornar `CORREÇÕES OBRIGATÓRIAS` 3 vezes sem convergência, aplicar `consultor:bloqueado` + `mantenedor:decisao` e escalar para Ricardo.
6. **Tratamento de mensagens antigas e concorrência:** ao retomar sessão, ordenar comentários por `created_at` ascendente, processar apenas `comment_id` ausentes de `processed_messages.json` e usar lock/commit atômico ao atualizar o registro.

---

## 6. Cadência de Verificação Periódica (Transparência sobre Infraestrutura)

- **Gatilhos obrigatórios (sempre ativos durante execução do Antigravity):**
  1. Início de cada sessão de trabalho;
  2. Antes de iniciar qualquer etapa crítica ou Gate;
  3. Após concluir uma implementação/PR;
  4. Antes de realizar merge;
  5. Antes de publicar release.
- **Rotina periódica proposta (`06:00`, `12:00`, `18:00`, `22:00` horário de Brasília — `America/Sao_Paulo`):**
  - **Estado real verificado em 2026-12-20:** **NÃO há infraestrutura contínua 24/7 ativa para o Antigravity** (o ambiente local executa sob demanda durante sessões abertas). Portanto, esta rotina **não está declarada como ativa**.
  - **Caminho futuro autorizado mediante aprovação:** implementar workflow agendado somente-leitura no GitHub Actions (`cron` em UTC equivalente a 06/12/18/22h BRT) para checar pendências e atualizar um resumo/notificação sem chamar APIs pagas nem aprovar PRs automaticamente.
  - **Complementaridade com o Muse:** o Muse já mantém no Drive o cron `coreminer-drive-consultor-consulta` (4h ancorado às 06h BRT, conforme `PROTOCOLO-COMUNICACAO-DRIVE.md`).
