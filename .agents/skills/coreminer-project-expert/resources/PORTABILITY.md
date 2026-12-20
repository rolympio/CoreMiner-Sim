# Portabilidade da Skill `coreminer-project-expert` (`agentskills.io`)

Esta skill segue o padrão aberto **Agent Skills (`SKILL.md` com frontmatter YAML `name`/`description` + carregamento progressivo)**.

## Compatibilidade Direta (Agentes com Acesso ao Repositório Local)

| Plataforma | Caminho / Mecanismo de Descoberta | Observação |
|---|---|---|
| **Google Antigravity / Gemini CLI** | `.agents/skills/coreminer-project-expert/SKILL.md` | Descoberta automática nativa no workspace |
| **OpenAI Codex** | `.agents/skills/coreminer-project-expert/SKILL.md` + `AGENTS.md` | Compatível diretamente no repositório |
| **GitHub Copilot** | `.agents/skills/coreminer-project-expert/SKILL.md` | Compatível com Agent Skills (`agentskills.io`) |
| **Anthropic Claude Code** | Link simbólico ou cópia para `.claude/skills/coreminer-project-expert/` | Reutiliza integralmente `SKILL.md`, `references/`, `scripts/` e `examples/` |
| **OpenCode (Modelos Locais / Air-Gapped)** | `.agents/skills/` ou `.opencode/skills/` + `AGENTS.md` | Operação 100% offline com `verify_environment.py` e MCP `stdio` |

## Incompatibilidade Direta com Microsoft 365 Copilot (Adaptador Obrigatório)

Esta skill **NÃO** pode ser usada diretamente para executar o CoreMiner-Sim no **Microsoft 365 Copilot** porque:
1. O M365 Copilot não registra scripts em `scripts/` como ferramentas executáveis;
2. Seu `CodeInterpreter` não possui acesso à rede nem permite `pip install coreminer`;
3. O M365 Copilot aceita apenas **MCP remoto (`Streamable HTTP` via HTTPS + Entra ID/OAuth)** ou **API Plugin OpenAPI (`ai-plugin.json`)**, nunca `stdio` local.

**Para distribuir conhecimento/fluxos aos usuários finais no M365 Copilot:**
- Criar pacote separado de usuário final (distinto das skills internas de dev) contendo:
  1. Manifesto `declarativeAgent.json` + `ai-plugin.json` (OpenAPI 3.1 ou MCP `Streamable HTTP` apontando para o backend corporativo CoreMiner);
  2. Skill procedural leve (`SKILL.md` < 20.000 caracteres, sem scripts Python locais) instruindo o agente sobre unidades, origens A–E, aviso de não validação em planta e quando invocar cada tool remota.
