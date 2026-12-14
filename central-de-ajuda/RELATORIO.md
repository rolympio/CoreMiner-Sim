# Relatório (aulas 01–12) — 2026-12-12

## Versão e diferenças em relação ao briefing

- Base usada: `c9b6833` (local, não publicado). O briefing fixava `561f0bb`. Entre os dois houve: remoção de toda menção ao MODSIM (módulos `modsim_*` renomeados; type_ids `plitt_modsim`→`plitt_species`, `hpgr_modsim`→`hpgr_two_zone`, `spiral_modsim`→`spiral_3p`) e o instalador Windows.
- Por decisão do dono, a ajuda **não menciona MODSIM** (o briefing falava em “biblioteca King/MODSIM”); o teste do site verifica isso.
- O link do rodapé para o commit não existe no GitHub até o push.

## Divergências entre o briefing e a interface (reproduzidas)

| Briefing | Interface real |
| --- | --- |
| Inserir blocos “pelo +” | Não há “+”: clicar no nome na paleta insere o bloco |
| Blocos posicionados | Nascem deslocados 30 px, quase sobrepostos |
| “Mostrar etiquetas” | O botão começa como “Ocultar etiquetas” |
| Confirmar valores | Não há confirmar; o valor vale ao digitar; histórico após ~0,4 s |
| **Colagem de planilha** (aula 04) | **Não suportada**: colar uma coluna numa célula a deixa inválida e não aplica o valor; colar um número único funciona. Tabelas inteiras entram por **Importar CSV ou Excel** |
| Dados medidos “de um ciclone compatível” (aula 08) | O botão **Calibrar** existe só em *Hidrociclone (Plitt)* e *Bateria de hidrociclones (Plitt)* |
| Ícone, cor e “posição das portas” (aula 09) | Ícone, cor e **Inverter (entradas à direita)**; não há posição livre por porta |
| Iniciar no Windows conforme README | O instalador em Releases ainda não foi publicado |

Observações: Shift+arrastar até a borda inferior do fluxograma desloca a vista; o campo Fração aceita 1,5 e só falha ao simular; mesmo após calibrar, o aviso “Modelo não calibrado nem validado em planta” continua aparecendo.

## Estado por aula

“Concluída tecnicamente” = o roteiro de gravação **falha** se um número divergir do texto; imagens, vídeo, artigo e exercício foram gerados da mesma execução. **Falta, em todas, revisão humana** (assistir e ouvir).

| Aula | Duração | Estado | Verificado | Pendências / limites |
| --- | --- | --- | --- | --- |
| 01 Primeira simulação | 1 min 16 s | **Parcial** | 12 iterações, 249,6%, linha do overflow, avisos | “Iniciar no Windows” só em texto; duração abaixo da meta (2 min) |
| 02 Montar um fluxo | 3 min 16 s | Concluída tecnicamente | 30/70 t/h, água 45/105; 3 projetos reabertos e simulados; Desfazer/Refazer | Único método de “limpar”: Shift+arrastar |
| 03 Abrir configurações | 1 min 26 s | **Parcial** | Aviso de malha, porta `input_3`, 7 faixas | Não testado **reduzir** entradas com dados preenchidos; espécies não editadas; abaixo da meta (3 min) |
| 04 Inserir alimentação | 1 min 38 s | Concluída tecnicamente | CSV e XLSX importados (valores conferidos), 3 mensagens de erro reproduzidas, colagem (limite), produto 200/100 | Seletor de arquivos do sistema não aparece (arquivo entregue ao campo); abaixo da meta |
| 05 Moagem em circuito fechado | 2 min 30 s | Concluída tecnicamente | Montagem manual = exemplo (tabela idêntica, 12 iterações, resíduo 2,2e-9) | Exercício (água ao underflow 0,3) **não gravado** |
| 06 Interpretar resultados | 1 min 59 s | Concluída tecnicamente | d50c 125→100: 249,6→288,1%, P80 106,7→88,5 µm | Exercício da nitidez não gravado |
| 07 Comparar cenários | 1 min 21 s | Concluída tecnicamente | Tabela de cenários (106,7 × 88,5), Salvar sem cenários, Limpar | Exercício não gravado |
| 08 Medições e Plitt | 2 min 21 s | Concluída tecnicamente (**dados sintéticos**) | RMS 1,21→0,03; F1 1,416, F2 0,921, F3 1,154; quadrados sobre a curva | Sem dados reais; só ciclone individual (bateria só descrita) |
| 09 Personalizar blocos | 1 min 54 s | Concluída tecnicamente | Saídas nomeadas, 80/12 e 20/28, persistência (equipamento sim; fluxograma não) | “Posição das portas” = inverter; mensagens de erro reproduzidas fora da gravação |
| 10 Salvar, reabrir, exportar | 1 min 27 s | Concluída tecnicamente | JSON com as 8 chaves; reaberto e simulado igual; Excel (5 abas) e CSV abertos por script | A gravação **não mostra** o Excel/CSV abertos (só os downloads) |
| 11 Minério de ferro | 1 min 55 s | Concluída tecnicamente | 300 t/h, 59,4%; recuperação da hematita 84,01% (cálculo na gravação); 10,5+5,1+84,0+0,4 = 100 | — |
| 12 Pelotamento | 1 min 46 s | Concluída tecnicamente | 3 iterações, 28,9%, correntes 128,94 / 10,25 / 18,69 / 28,94 / 100,00 | Exercício do corte inferior testado **fora** da gravação (28,9→86,2%) |

Todas as durações ficaram abaixo das metas do briefing (2 a 6 min), porque os vídeos mostram só o essencial e o roteiro é objetivo.

## Evidências e limites técnicos

- Gravação: Playwright/Chromium headless, 1920×1080, vídeo nativo a **25 fps** recodificado a 30 fps (não é 30 fps real); cursor desenhado por sobreposição; sem diálogos do sistema.
- Sincronia: o áudio é posicionado pelos instantes medidos no gravador (erro esperado < 0,5 s; conferido por quadros em um ponto da aula 02).
- Legendas: texto do roteiro com tempo proporcional dentro de cada trecho (não alinhamento por palavra).
- Voz: ElevenLabs (Scheila, `eleven_multilingual_v2`), ~15,8 mil caracteres narrados nas 12 aulas, mais um teste e duas conferências Whisper (aula 02). A pronúncia das aulas 03–12 **não** foi auscultada nem transcrita.
- Acessibilidade: foco visível, “pular para o conteúdo”, trilha, legendas, contraste calculado à mão; **sem** auditoria automática. Teste em celular real não feito (emulação).
- Tamanho: `dist/` ≈ 132 MB (MP4 ≈ 100 MB); veja o README para limites de hospedagem.
- Catálogo (55 equipamentos, da API): **sem** capturas, referências nem exercícios por equipamento (fase 3).
- Diagnóstico: 12 mensagens/situações reais reproduzidas. O diagnóstico de modelos próprios por arquivo `.py` não foi coberto.

## Testes do site (`tools/testar-site.mjs`, 24 verificações, todas OK)

Subdiretório `/ajuda/central/`; busca com/sem acento e caixa; filtros (por assunto e “Todas”); vídeo sob demanda sem autoplay; capítulos, links no instante e legendas; Range 206; galeria e Esc; Tab; links internos e imagens (com alt) de todas as páginas; sem rolagem horizontal a 390 px; nenhuma requisição ao simulador nem externa; sem erros de console; `dist/` sem “modsim” e sem caminhos privados. PDF de impressão da aula 02 (8 páginas) conferido.
