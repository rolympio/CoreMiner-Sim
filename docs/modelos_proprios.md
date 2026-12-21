# Meus modelos

Cada arquivo `.py` da pasta `modelos` (ao lado do executável; em desenvolvimento, na raiz do repositório) vira um equipamento no grupo **Meus modelos**.

> **Atenção:** o arquivo é código com acesso total ao computador. Use só modelos de origem conhecida.

## Passo a passo

1. Copie o exemplo (`_ciclone_neural.py` na pasta `modelos`, ou `examples/models/ciclone_neural.py`) com outro nome. Use só letras minúsculas, números e `_`. Nomes que começam com `_` são ignorados.
2. Edite.
3. Teste: `CoreMinerSim-console.exe --testar-modelo modelos\meu_modelo.py` (a versão de terminal do programa; o `CoreMinerSim.exe` abre só a janela). O teste usa uma alimentação fictícia (minerais `minerio` e `ganga`, 5 peneiras): um modelo que dependa dos nomes dos seus minerais falha nele e funciona no projeto.
4. Reinicie o programa. Toda alteração no arquivo exige reiniciar.

## O que o arquivo define

| Nome | Obrigatório | O que é |
|---|---|---|
| `calcular(entradas, p)` | sim | O modelo |
| `SAIDAS` | sim | Lista com os nomes das saídas |
| `ENTRADAS` | não | Nomes das entradas; padrão `["feed"]` |
| `NOME`, `VERSAO` | não | Nome na paleta e versão |
| `PARAMETROS` | não | Números editáveis na tela: `{"nome": {"padrao": 1, "unidade": "-", "descricao": "..."}}` |
| `FAIXAS` | não | Onde o modelo vale: `{"chave": (mínimo, máximo)}` |

Chaves de `FAIXAS`: `percentual_solidos`, `solidos_tph`, `agua_tph`, `p80_um` (medidas na **primeira entrada**) ou o nome de um parâmetro. Fora da faixa, os resultados mostram um aviso.

Cada item de `entradas` é um dicionário:

| Chave | Conteúdo |
|---|---|
| `solidos` | matriz [classe, mineral] em t/h, da classe mais grossa ao fundo |
| `agua` | t/h |
| `aberturas_um`, `tamanhos_um` | peneiras e tamanho representativo de cada classe, em µm |
| `especies`, `densidades` | nomes e t/m³ |

`calcular` devolve, para cada saída, o par `(solidos, agua)`.

## Regras

- **Balanço:** para cada mineral e para a água, o que sai tem de ser igual ao que entra. Nada é corrigido: a simulação para e diz o equipamento.
- **Mesma entrada, mesma resposta.** Sem sorteios nem memória entre chamadas, ou o reciclo não converge.
- Com todas as entradas vazias (começo de um reciclo), `calcular` não é chamado.
- **Rede neural:** faça a rede prever a *fração* de cada classe que vai a cada saída e aplique essa fração à alimentação. O balanço fecha sozinho.
- **Bibliotecas:** no executável há NumPy, SciPy (as partes que o programa embute) e a biblioteca padrão que ele já usa. PyTorch, TensorFlow e outras não estão.
- O projeto guarda uma impressão digital (SHA-256) do arquivo `.py`, e avisa se ele mudar. Arquivos auxiliares lidos pelo modelo não entram nessa conferência. "Restaurar valores iniciais" no bloco aceita a versão nova.
