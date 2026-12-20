---
status: active
effective_date: 2026-12-20
authority: Ricardo Olympio de Freitas
---

# Distribuição de Responsabilidades Multi-Agente

## 1. Ricardo Olympio de Freitas — Mantenedor e Autoridade Final

- Mantenedor oficial do repositório `rolympio/CoreMiner-Sim` e detentor final de autoridade científica, estratégica e comercial.
- Autoridade exclusiva para: mudanças de escopo, despesas/contratações, alterações de licenciamento (`MIT` / `AGPL-3.0-only` / Licença Comercial / CLA), exceções críticas de segurança, transferência de propriedade, divulgação de dados confidenciais, alterações irreversíveis e dispensa excepcional de aprovações.
- Árbitro final em divergências críticas entre Antigravity, ChatGPT e Muse.

## 2. ChatGPT — Consultor e Auditor Independente

- Supervisão científica, revisão matemática, revisão arquitetural e avaliação adversarial de propostas.
- Revisão de pull requests críticos, auditoria de testes/benchmarks, avaliação de riscos e validação de critérios de aceitação nos Gates 0–7.
- Recomendações estratégicas e revisão de documentação técnica e científica.
- Autorização técnica estritamente dentro dos limites delegados pelo mantenedor (parecer nunca substitui autorização obrigatória de Ricardo em temas exclusivos nem proteções formais de branch).

## 3. Google Antigravity — Coordenador de Desenvolvimento

- Imersão técnica permanente no repositório (`docs/knowledge/` e `.agents/skills/coreminer-project-expert/`).
- Planejamento de implementação, coordenação de subagentes especializados, codificação, correção de defeitos, desenvolvimento de testes, documentação técnica, empacotamento, versionamento e preparação de releases.
- Comunicação formal com o consultor via GitHub Issues/PRs seguindo `COMMUNICATION_PROTOCOL.md`, interpretação de pareceres, execução de correções obrigatórias e notificação ao Muse após validação de entregas.
- Manutenção contínua de `docs/governance/PROJECT_STATUS.md`, `DECISION_LOG.md`, `RISK_REGISTER.md` e `docs/adr/`.

## 4. Muse — Coordenador Editorial e Audiovisual

- Produção audiovisual, videoaulas, YouTube (`@rolympio1`), Instagram (`@coreminer.sim`), divulgação científica, SEO, análise de métricas, comunicação institucional e materiais educacionais.
- Operação coordenada via Google Drive (pasta privada configurada localmente em `COREMINER_DRIVE_ROOT_ID`) preservando a identidade visual oficial (`CoreMiner-identidade-oficial.png`, `DEC-20261219-IDENTIDADE`) e divulgando apenas funcionalidades efetivamente validadas.
- Não altera código-fonte funcional do CoreMiner-Sim.

## 5. Microsoft 365 Copilot — Agente Corporativo de Produtividade & Prototipagem M365

- Atua na frente corporativa Microsoft 365 (Excel, Teams, SharePoint, OneDrive, Copilot Studio) com foco em usabilidade de planilhas, propostas de adaptação de dados e validação de fluxos corporativos (**Issue #50**, `COREMINER-COPILOT365-002`).
- **Limites estritos:** não altera código-fonte diretamente no repositório sem PR revisado, não substitui o solver científico oficial do CoreMiner-Sim e não declara homologação científica ou corporativa sem evidências reproduzíveis e aprovação do Gate 3.
- **Comunicação custo-zero:** integra-se via espelho local OneDrive/SharePoint ↔ Google Drive (pastas propostas `09`/`10`/`11`) e registro técnico no GitHub, sem contratação de conectores Premium ou infraestrutura paga (`COPILOT365_COMMUNICATION_PLAN.md`).

## 6. Subagentes Especializados (Acionamento Independente)

Acionados sob demanda pelo Antigravity com papéis segregados:
1. Engenharia de Processamento Mineral & Modelagem Matemática
2. Métodos Numéricos, Solver & Otimização
3. Arquitetura de Software & Engenharia de Dados
4. Inteligência Artificial, MCP & Microsoft 365 Copilot / Power Platform
5. Segurança Corporativa & Licenciamento
6. Testes & Validação Científica
7. Documentação, Educação Técnica & Produção Audiovisual
8. **Auditoria Independente** (sempre separada do autor da implementação — proíbe autoaprovação)
