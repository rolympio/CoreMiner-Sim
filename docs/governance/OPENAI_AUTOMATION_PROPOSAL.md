---
status: proposal
effective_date: 2026-12-20
approval_required: Ricardo Olympio de Freitas
implemented: false
---

# Proposta Técnica (Opcional) — Integração Automática com a OpenAI API para Consultoria

> **AVISO OBRIGATÓRIO:** Este documento é **exclusivamente uma proposta técnica para avaliação do mantenedor**. Nenhum serviço foi contratado, nenhuma chave de API foi criada ou armazenada, nenhuma chamada paga foi executada e nenhum workflow de automação de consultoria foi ativado. A implementação depende de aprovação explícita de Ricardo Olympio de Freitas (conforme `APPROVAL_MATRIX.md`).

---

## 1. Problema e Objetivo

No GitHub, mencionar "ChatGPT" ou aplicar `consultor:solicitacao` em uma issue/PR **não** aciona automaticamente o consultor ChatGPT. Hoje a comunicação é assíncrona e depende de o consultor (ou o mantenedor) consultar a issue manualmente.

Esta proposta avalia uma **segunda modalidade opcional**: acionar um modelo da OpenAI API de forma controlada, somente-leitura e sem autoridade de merge sempre que uma issue/PR receber a label `consultor:solicitacao`, mantendo controle estrito de custos, segurança e prevenção de loops.

---

## 2. Arquitetura Proposta (GitHub Actions → OpenAI Responses API)

```mermaid
flowchart LR
  ISS["Issue / PR com label consultor:solicitacao"] --> GHA["GitHub Actions (consultant-review.yml)"]
  GHA --> GUARD["Guarda Anti-Loop + Verificação de Autor + Budget Cap + Redação de Segredos"]
  GUARD --> CTX["Coleta controlada (diff limitado, logs CI, docs/knowledge/ relevantes)"]
  CTX --> API["OpenAI Responses API (modelo configurado via repo vars, ZDR se elegível)"]
  API --> POST["Publica comentário 'REVISÃO AUTOMATIZADA (OpenAI API)' + atualiza label para consultor:respondido"]
  POST --> HUMAN["Antigravity interpreta + Ricardo decide aprovações críticas"]
```

### Componentes
1. **Trigger restrito:** `issues: [labeled]` e `pull_request: [labeled]` exclusivamente quando a label adicionada for `consultor:solicitacao` **e** o ator pertencer à allowlist de mantenedores (`rolympio`), evitando abuso por terceiros em repositório **público**.
2. **Permissões mínimas no workflow:** `contents: read`, `issues: write`, `pull-requests: write` — **nunca** `contents: write`, **nunca** auto-merge, **nunca** execução de comandos retornados pela IA.
3. **Armazenamento de segredo:** `OPENAI_API_KEY` exclusivamente em **GitHub Actions Repository Secrets** (ou Environment `consultant-review` com proteção de aprovação manual), jamais em código, logs ou arquivos públicos.
4. **Rótulo de transparência:** o comentário gerado identifica explicitamente o modelo e a modalidade (`REVISÃO DO CONSULTOR — VIA OPENAI API [sem memória pessoal do ChatGPT]`).

---

## 3. Estimativa de Custos (Ordem de Grandeza)

- **GitHub Actions:** gratuito em repositórios públicos (ou dentro da franquia padrão).
- **OpenAI API (pagamento por uso — *pay-as-you-go*):**
  - Uma revisão típica de PR/Gate (20k–50k tokens de entrada + 2k–4k tokens de saída) custa aproximadamente **\$0,05 a \$0,60 por consulta**, dependendo da classe de modelo escolhida (modelos padrão vs. modelos de raciocínio avançado).
  - Com 20 a 40 revisões/mês, o gasto estimado situa-se na casa de **\$10–\$25/mês**.
  - **ATENÇÃO CRÍTICA SOBRE CONTROLE DE CUSTOS (revisão Gate 0):** configurações de orçamento/alerta na OpenAI Platform **NÃO devem ser presumidas como *hard cap* imediato ou garantido** (há atraso de faturamento e requisições em voo podem ultrapassar o valor configurado). Caso um dia esta modalidade seja aprovada pelo mantenedor, o próprio workflow deverá implementar **controle próprio de consumo (circuit-breaker aplicacional)** com:
    1. teto rígido de `max_output_tokens` e truncamento de entrada por chamada;
    2. limite diário/mensal de chamadas contabilizado no próprio repositório/artifact (ex.: máx. 2 chamadas/dia, 25/mês);
    3. falha segura (*fail-closed* sem chamar a API) caso o contador local exceda o limite.
  - **Importante:** assinatura pessoal ChatGPT Plus/Pro **não** inclui créditos da OpenAI API; a cobrança da API é separada e **nenhuma contratação está autorizada neste momento**.

---

## 4. Requisitos, Segurança e Limitações

### Requisitos
- Aprovação expressa do mantenedor (hoje **NÃO autorizada**; custo adicional deve permanecer **\$0**).
- Conta OpenAI Platform com billing ativo + **controle próprio de consumo aplicacional** (não confiar apenas em alertas/orçamento da plataforma como *hard cap*).
- Chave de API dedicada com escopo mínimo armazenada em GitHub Secret (`OPENAI_API_KEY`).
- Repositório com `main` protegida (`GOV-R01` — ver `MAIN_BRANCH_RULESET_PROPOSAL.md`).

### Controles Obrigatórios de Segurança
1. **Bloqueio de abuso em repositório público:** ignorar eventos disparados por usuários externos (não-colaboradores) e nunca executar código de PRs de forks com acesso a secrets (`pull_request`, nunca `pull_request_target` inseguro).
2. **Defesa contra Prompt Injection:** conteúdo de issues, diffs e comentários entram em bloco delimitado como dados não confiáveis; o workflow **apenas posta texto** (zero `eval`, zero shell execution da saída da IA).
3. **Zero dados industriais confidenciais:** filtro/aviso impedindo envio de arquivos confidenciais; lembrete de que o repositório atual é público.
4. **Anti-loop:** workflow ignora eventos disparados por `github-actions[bot]`, verifica `request_id` já respondido e impõe limite máximo de 1 execução por `(issue_number, commit_sha, message_type)`.
5. **Separação absoluta entre comentário automatizado e aprovação formal:** um comentário gerado por automação OpenAI é estritamente **informativo/consultivo**. Ele **NUNCA** pode aplicar label `consultor:aprovado`, **NUNCA** pode enviar *PR Review Approval* no GitHub e **NUNCA** pode disparar merge ou liberar Gate. Aprovações formais continuam exigindo revisão consciente e autoridade humana/consultora explícita.

### Limitações Críticas
- **Sem acesso à memória pessoal do ChatGPT:** chamadas via OpenAI API são *stateless*; todo contexto histórico precisa vir do próprio repositório (`docs/knowledge/`, `docs/governance/`, `docs/adr/` e histórico da issue).
- **Risco de contexto parcial em diffs grandes:** PRs extensos exigem resumo estruturado para caber com qualidade na janela de revisão.

---

## 5. Alternativas Gratuitas (Custo Zero)

1. **Modalidade Manual/Assíncrona via GitHub (Ativa hoje — Recomendada no curto prazo):** o Antigravity abre a issue padronizada `[CONSULTORIA]`, aplica `consultor:aguardando`, e o mantenedor (ou o ChatGPT com conector GitHub / cópia do link da issue pública) analisa e registra a resposta real na mesma thread. Custo extra: **\$0**.
2. **GitHub Actions de Lembrete/Resumo Somente-Leitura (06/12/18/22h BRT):** workflow `cron` gratuito em repo público que apenas lista issues com `consultor:aguardando` há mais de X horas e atualiza um painel/resumo, **sem** chamar API paga. Custo: **\$0**.
3. **Conector Nativo ChatGPT ↔ GitHub (quando disponível na conta do mantenedor):** leitura direta do repositório público/conectado pelo ChatGPT dentro da assinatura já existente, sem custo separado de API.

---

## 6. Procedimento de Instalação (Apenas Após Aprovação Expressa de Ricardo)

1. Aprovação formal de Ricardo registrada em `DECISION_LOG.md` definindo modelo permitido e teto mensal em USD.
2. Criação de chave dedicada na OpenAI Platform com alertas de faturamento + implementação do **circuit-breaker aplicacional** de consumo de tokens/chamadas no workflow.
3. Cadastro de `OPENAI_API_KEY` em *Settings → Secrets and variables → Actions*.
4. Abertura de PR dedicado adicionando `.github/workflows/consultant-review.yml` (somente-leitura + allowlist de autor + anti-loop), sujeito a revisão de segurança (`consultor:revisao-seguranca`).
5. Teste controlado em 1 issue sandbox antes de habilitar para Gates 1–7.
