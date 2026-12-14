# Importação e exportação de dados via Excel: especificação (rascunho para aprovação)

Estado: **proposta, sem código**. Hoje existe `src/coreminer/spreadsheet.py`: exporta resultados (xlsx/csv) e importa só a
alimentação (cabeçalho com os nomes das espécies, uma linha por classe, em t/h), pelos endpoints `/api/export/{kind}` e
`/api/import/feed`. Não há planilha-modelo nem mapeamento de colunas.

## 1. Princípio

Uma única porta de entrada, **Importar dados**, com três caminhos que desembocam na **mesma tela de conferência**.
Nada é aplicado ao projeto sem o usuário confirmar. O programa funciona 100% offline; a IA é opcional.

```
Importar dados ─┬─ 1. Planilha-modelo  ──┐
                ├─ 2. Minha planilha    ─┼─► leitura e validação ─► CONFERÊNCIA ─► confirmar ─► projeto
                └─ 3. Ajuda (IA/suporte)─┘
```

## 2. Caminho 1: planilha-modelo (gerada pelo programa)

Botão **Baixar planilha-modelo**; o `.xlsx` sai ajustado ao projeto aberto:

| Aba | Conteúdo |
|---|---|
| Leia-me | 5 linhas de instrução, versão do modelo, aviso de que os valores de exemplo não são dados reais |
| Alimentação | classes de tamanho nas linhas, espécies nas colunas, t/h; exemplos em cinza |
| Dados medidos | granulometria medida por corrente, para calibrar |
| Peneiras | malhas (abertura) |
| Equipamentos (etapa 3) | parâmetros por equipamento |
| _meta (oculta) | código e versão do modelo, para o importador reconhecer a planilha |

- Células de entrada coloridas; lista suspensa onde há opções; validação de dados (número onde é número, faixas).
- Nomes de espécies e classes já escritos (vêm do projeto).

## 3. Caminho 2: assistente de mapeamento (planilha do próprio usuário)

1. Escolher o arquivo; mostrar as primeiras linhas.
2. O usuário indica o que é cada coluna; o programa sugere por nome do cabeçalho e por unidade ("µm", "% passante").
3. Escolher o tipo: passante, retido ou retido acumulado; em % ou t/h; sentido das classes.
4. Salvar o mapeamento com um nome ("Laboratório X") e reaplicá-lo nos próximos arquivos.

Sugestão automática **sem IA** primeiro: correspondência aproximada de cabeçalhos e de unidades.

## 4. Caminho 3: ajuda (IA ou suporte), opcional

- **A IA só propõe** o mapeamento (cabeçalhos mais 3 a 5 linhas de exemplo) e explica problemas em linguagem simples.
  O resultado vai para a tela de conferência; as regras de validação são fixas e não dependem da IA.
- Destinos configuráveis pelo usuário:
  - **Modelo local (Ollama):** nada sai do computador. Recomendado para dados industriais.
  - **Chave própria na nuvem (por exemplo Gemini ou Groq):** o usuário informa a chave; ela fica só no computador dele.
- **Não** embutir chave no instalador e **não** operar um servidor gratuito de IA para os clientes (custo, abuso, responsabilidade).
- Envio de planilha à equipe de suporte: só por ação explícita do usuário, com o mesmo aviso de privacidade e um canal a definir.

### 4.1 Privacidade: aviso e aprovação (obrigatórios)

Regras:
1. Nenhum envio sem aprovação explícita, **a cada envio**. "Lembrar para este projeto" vem desligado e é revogável.
2. O aviso mostra o **conteúdo exato** (prévia editável de cabeçalhos e linhas) e o destino.
3. Texto diferente para nuvem e local; no local diz que nada sai da máquina.
4. O botão **Enviar** só é habilitado após a caixa "Entendi e autorizo o envio deste trecho agora".
5. Recusar leva ao mapeamento manual, sem perda de função.
6. Registro local do que foi enviado, quando e para onde.
7. Primeira configuração da nuvem: tela única explicando o risco e onde a chave é guardada.

Texto (nuvem):

> **Enviar parte da sua planilha para uma IA?** Para sugerir quais colunas são quais, o CoreMiner Sim vai enviar o trecho
> abaixo para o serviço **«provedor»** (internet), usando a sua chave. **Será enviado:** *(prévia editável)*. **Não será
> enviado:** o restante da planilha, o projeto e o nome do arquivo. **Atenção:** dados enviados saem do seu computador e,
> conforme o provedor e o plano, podem ser guardados ou usados para treinar modelos. Se a planilha for confidencial, não
> envie, use o modo local, ou troque os valores na prévia.
> ☐ Entendi e autorizo o envio deste trecho agora. **[Não enviar, mapear manualmente] [Usar modelo local] [Enviar]**

Texto (local):

> **Usar a IA local?** O trecho abaixo será analisado pelo modelo instalado neste computador. **Nada sai da sua máquina.**
> *(prévia)* **[Cancelar] [Analisar]**

A frase sobre treino depende do provedor e do plano; **confirmar a política vigente do provedor antes de publicar**.
Revisão do texto por quem cuida de LGPD/conformidade se o software for usado por empresas.

## 5. Tela de conferência (comum aos três caminhos)

Mostra o que foi entendido ("14 classes × 3 espécies; soma da alimentação 120 t/h; 2 avisos"), com tabela e gráfico
prévios, avisos (números fora de faixa, soma ≠ 100 %, classes fora de ordem) e, quando já houver dados calibrados,
**antes → depois**. Botões: Corrigir mapeamento, Cancelar, Confirmar.

## 6. Leitura e validação (núcleo comum)

- Números em pt-BR (vírgula decimal, ponto de milhar), células mescladas, linhas vazias, texto no meio de números.
- Unidades e sentido das classes explícitos; nunca assumir em silêncio.
- Limite de tamanho do arquivo (já existe `MAX_BYTES`); leitura sem executar macros nem fórmulas externas.
- Erros em português, com a célula (ex.: "Alimentação!C7: esperado número, veio 'n/d'").

## 7. Etapas de entrega

1. Núcleo de leitura/validação, tela de conferência e **planilha-modelo de alimentação e dados medidos**.
2. Assistente de mapeamento com mapeamentos salvos.
3. Parâmetros de equipamentos (exportar, editar no Excel, reimportar) com "antes → depois".
4. Ajuda por IA (local primeiro, depois chave própria na nuvem), com o aviso da seção 4.1; envio ao suporte quando houver canal.

## 8. Testes e critérios de aceite

- Roundtrip: exportar o modelo, preencher e importar devolve os mesmos números.
- Planilhas de teste: pt-BR e en-US, células mescladas, cabeçalhos em outra ordem, unidades diferentes.
- Nenhum envio de rede sem aprovação (teste que falha se houver requisição antes do "Enviar").
- Antes de decidir a IA: medir a taxa de acerto do mapeamento com 5 a 10 planilhas reais e diferentes.

## 9. Em aberto (decisões do dono do produto)

- Canal e responsável pelo recebimento, se houver envio ao suporte.
- Política de sobrescrever dados calibrados (recomendado: sempre avisar).
- Provedor de nuvem inicial para a chave própria e texto final de privacidade.

## 10. Estado da etapa 1 (implementada na branch `feat/importacao-excel`)

Feito: núcleo de leitura e validação (`src/coreminer/template.py`), `POST /api/template`, `POST /api/import/template`,
botões **Planilha-modelo** e **Importar dados** e a tela **Conferir antes de importar** (antes → depois, medidas, avisos;
Cancelar não altera nada; a importação é um único passo de Desfazer). Aula 13 da Central de Ajuda.

Diferenças em relação ao desenho acima:

- A planilha-modelo sai **preenchida com os valores atuais do projeto** (não há valores de exemplo em cinza), o que permite
  exportar, editar e reimportar.
- Não há aba editável de malhas: mudar as aberturas redimensiona todas as alimentações. As aberturas aparecem só como
  rótulos; se o projeto mudar espécies ou malhas depois de gerar a planilha, a importação é recusada com a explicação.
- O arquivo vai à API em base64 dentro de um JSON junto com o projeto (sem dependência de upload multipart).
- O aviso de alimentação vazia só aparece quando sólidos **e** água estão em zero (alimentação só de água é válida).
- Aba "Equipamentos" (etapa 3) e ajuda por IA (etapa 4) **não** foram feitos.

## 11. Estado da etapa 2 (assistente "Minha planilha")

Feito: `src/coreminer/mapping.py`, `POST /api/import/inspect` (abas, primeiras linhas, sugestão de colunas por nome de
cabeçalho, sem IA) e `POST /api/import/mapped` (lê uma alimentação para a mesma tela de conferência). Interface: botão
**Minha planilha** e `MappingDialog`; mapeamentos salvos no navegador (`localStorage`), por nome.

Limites desta versão: uma alimentação por vez; valores em t/h por classe ou % do total; sentido das classes (grossa→fina
ou o inverso). Não há passante/retido acumulado, nem coluna de abertura reconhecida por unidade, nem dados medidos no
assistente.
