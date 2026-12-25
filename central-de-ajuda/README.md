# Central de Ajuda do CoreMiner Sim

Site estático em português, independente do simulador. Conteúdo: **15 aulas** (artigo + vídeo + exercício; a aula 15, estudo de planta, vídeo com voz sintética gerada por Edge TTS, não ElevenLabs), catálogo gerado do núcleo (55 equipamentos), diagnóstico (mensagens reais) e glossário. Pendente (fase 3): capturas, exercícios e referências por equipamento no catálogo.

Versão documentada: commit local `c9b6833` (main, ainda não publicado no GitHub) de 2026-12-12. O briefing citava `561f0bb`; as diferenças estão em `RELATORIO.md`.

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `fonte/aulas/*.md` | artigos (frontmatter JSON + Markdown) |
| `fonte/roteiros/*.json` | texto narrado por trecho |
| `fonte/paginas/` | catálogo (gerado), diagnóstico, glossário |
| `site/` | CSS e JS do site |
| `tools/` | gravação, montagem, geração e testes |
| `originais/` | PNG e WebM originais, áudios, `timeline.json` por aula |
| `midia/` | MP4, WebVTT, capa e WebP publicáveis |
| `projetos/` | JSON de exercício (inicial, solução) |
| `dist/` | **site publicável** |
| `inventario-midias.json` | manifesto por arquivo |

## Requisitos

Node 26 e o ffmpeg no PATH. Os scripts importam o `playwright-core` de `D:\Repos\lemo-opuscar\node_modules` (caminho fixo no início de `tools/lib.mjs`) e usam o Chromium headless já instalado pelo Playwright. A voz vem do MCP do ElevenLabs (cada trecho consome créditos; não regerar sem necessidade).

## Comandos testados

```
# gerar o site (a partir de fonte/, midia/ e projetos/)
node tools/site.mjs

# ver localmente, sob um subdiretório, com suporte a Range:
node tools/servir.mjs 8099          # http://127.0.0.1:8099/ajuda/central/

# testes do site (navegação, busca, filtros, vídeo, legendas, links, mobile, privacidade)
node tools/testar-site.mjs

# regenerar o catálogo (exige a API em :8000)
node tools/catalogo.mjs && node tools/site.mjs
```

## Refazer uma aula

Pré-requisito: API (`uv run --locked uvicorn coreminer.api:app`) e interface (`npm run dev --prefix web -- --strictPort`) rodando.

```
sh tools/rodar.sh 02         # normaliza os áudios, grava (tools/gravar-02.mjs), monta a mídia e verifica os números
node tools/verificar-02.mjs  # reabre os projetos, simula e confere os números
node tools/inventario.mjs && node tools/site.mjs
```

O gravador pausa em cada passo pelo maior entre a ação e a duração do áudio; o WebVTT usa as mesmas durações. As gravações falham de propósito se os números diferirem do roteiro.

## Publicar (não executado; só com autorização)

- **GitHub Pages:** copie o conteúdo de `dist/` para uma branch `gh-pages` (ou pasta `docs/`) e ative o Pages. Os caminhos são relativos: funciona em `https://<usuário>.github.io/CoreMiner-Sim/`.
- **Mídia grande:** os MP4 somam ~30 MB; o limite do Pages é por arquivo (100 MB) e do repositório (~1 GB). Se crescer, hospede `media/` em armazenamento público com `Accept-Ranges` e `Content-Type: video/mp4`, e ajuste o prefixo em `tools/site.mjs` (`media/`).
- **Atualizar uma mídia:** refaça a aula, rode `montar`, `inventario` e `site`, publique `dist/` de novo.
- **Reverter:** `git revert` do commit de publicação (ou republique o `dist/` anterior); não há estado fora dos arquivos.
- **Link a partir do app:** basta um `<a href="…/CoreMiner-Sim/">Ajuda</a>`; nada no app precisa mudar. Não foi feito.

## Cuidados

- Não versione `originais/` e `midia/` no repositório principal sem decidir onde ficam (tamanho).
- Narração sintética (voz gerada); a licença para uso público da voz depende do plano ElevenLabs do dono.
- Todos os parâmetros dos exemplos são didáticos: **não são validação em planta**.
