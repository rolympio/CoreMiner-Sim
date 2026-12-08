# Modelos definidos pelo usuário: viabilidade e desenho

2026-12-08. **Proposta, aguardando aprovação.** Nada foi implementado no produto.

## Intenção

O usuário põe no fluxograma um modelo próprio, escrito em Python ou MATLAB, ou já treinado (rede neural, por exemplo), sem mexer no núcleo. É considerado essencial pelo dono do projeto.

**Não é objetivo:** treinar modelos dentro do CoreMiner; executar código de origem desconhecida com segurança.

## O que existe

- Plugin por entry point (`equipment.py`). Funciona, mas exige empacotar e instalar por linha de comando.
- `custom.separator`: só reparte massa por frações fixas.
- Protótipo descartável (fora do repositório): uma função em um `.py`, carregada em tempo de execução e envolvida em `Equipment`, com uma pequena rede de pesos fixos no lugar do ciclone, convergiu em 8 iterações (resíduo 2e-8 t/h). **Não foi testado dentro do executável.**
- Falha encontrada: se o modelo não conserva massa, o erro é "Balanço global não fecha", sem dizer qual equipamento.

## Abordagens

| Abordagem | Benefício | Risco | Esforço* | Decisão |
|---|---|---|---|---|
| Plugin por pacote (atual) | Completo | Difícil para engenheiro | P (modelo e guia) | Manter para quem programa |
| **Um arquivo `.py` em uma pasta** | Simples; qualquer cálculo com NumPy/SciPy | Código com acesso total | M | **Fazer primeiro** |
| Código digitado na tela / dentro do projeto | Mais cômodo | Abrir um projeto recebido executaria código | M | Não fazer agora |
| Fórmulas em texto | Sem código | Não atende rede neural | M | Não fazer |
| **ONNX** (modelo treinado) | Redes de PyTorch, scikit-learn e MATLAB, sem instalar nada | Só o que for exportável | P | **Fazer em segundo** |
| MATLAB ao vivo | Roda o `.m` original | Exige MATLAB instalado e licença | G | Só com um caso concreto |

\* P, M, G = pequeno, médio, grande. É estimativa minha, não medida.

## Respostas às perguntas

1. **Plugin mais amigável:** um modelo pronto e um guia. Pouco esforço, mas não elimina o empacotamento; por isso o arquivo único.
2. **Executar código do usuário com segurança:** não há isolamento confiável dentro do processo. O RestrictedPython [declara não ser um sandbox](https://restrictedpython.readthedocs.io/en/latest/idea.html). Um processo separado protege contra travamento, não contra acesso aos seus arquivos. A regra é de confiança: rodar só modelo de origem conhecida, e dizer isso na tela.
3. **Reprodutibilidade:** o projeto guarda o tipo, os parâmetros e o SHA-256 dos arquivos do modelo. Modelo ausente ou diferente gera aviso. O código não vai dentro do `.json`.
4. **Executável:** carregar `.py` de uma pasta não muda o empacotamento; o modelo só pode usar bibliotecas embutidas. ONNX acrescenta o `onnxruntime` (instalador de cerca de 13 MB, valor aproximado).
5. **MATLAB:** não no caminho principal. O R2021a aceita Python [até 3.8](https://www.mathworks.com/help//releases/R2021a/matlab/matlab_external/install-supported-python-implementation.html), então a ligação direta com o CoreMiner (3.12) não funciona; [versões recentes aceitam 3.12](https://mathworks.com/support/requirements/python-compatibility.html). Redes do MATLAB podem sair por [`exportONNXNetwork`](https://www.mathworks.com/help/deeplearning/ref/exportonnxnetwork.html), que pede o complemento conversor de ONNX.
6. **Testes obrigatórios:** ver "Conferências".
7. **Erros na tela:** nome do equipamento, arquivo, linha e mensagem.

## Desenho (primeira entrega)

Pasta `modelos/` ao lado do executável (em desenvolvimento, na raiz). Cada arquivo é um equipamento:

```python
NOME = "Ciclone neural"
VERSAO = "1"
ENTRADAS = ["feed"]
SAIDAS = ["overflow", "underflow"]
PARAMETROS = {"d50": {"padrao": 125, "unidade": "µm", "descricao": "Tamanho de corte"}}
FAIXAS = {"percentual_solidos": (40, 70)}  # opcional: domínio de treino


def calcular(entradas, p):
    feed = entradas[
        "feed"
    ]  # solidos[classe, espécie], agua, tamanhos_um, aberturas_um, especies, densidades
    ...
    return {"underflow": (solidos, agua), "overflow": (solidos, agua)}
```

- Um carregador transforma o arquivo em uma subclasse de `Equipment` com `type_id` `usuario.<arquivo>`. O contrato atual não muda.
- Paleta ganha o grupo "Meus modelos"; formulário gerado de `PARAMETROS`.
- Arquivo com erro aparece como indisponível, com a mensagem; não derruba o programa (diferente do plugin instalado, que hoje derruba).
- Recarregar exige reiniciar o programa.
- **Segurança:** o código só entra copiando o arquivo para a pasta. Nunca pela API, pela tela ou por um projeto aberto.

### Conferências

Em toda execução, apontando o equipamento: formato correto, valores finitos e não negativos, e balanço de sólidos por espécie e de água. Nada é corrigido em silêncio.

Um botão ou comando "testar modelo" roda com uma alimentação de exemplo e vazão zero (o reciclo começa vazio) e repete a chamada: respostas diferentes para a mesma entrada impedem a convergência.

Com `FAIXAS`, os resultados avisam "fora da faixa do modelo". A faixa vem do autor do modelo, o que resolve para esses modelos o alerta de extrapolação pedido pela auditoria.

**Rede neural:** o recomendado é a rede prever frações de partição (por classe e espécie) e o código aplicar essas frações à alimentação. Assim o balanço fecha por construção.

### Segunda entrega: ONNX

Incluir `onnxruntime` no executável e um modelo de exemplo `.py` que lê um `.onnx` ao lado. Não há bloco novo. O SHA-256 cobre os dois arquivos.

## Riscos de regressão

Baixos: carregador novo e um campo opcional no projeto. Atenção a: o balanço por equipamento passa a valer para plugins já existentes; versões antigas do programa recusam projetos que tragam o campo novo.

## Fica a cargo da implementação

Nomes internos, formato exato do aviso e do comando de teste.

## Em aberto (decisão do dono)

- Há um modelo real para servir de caso de teste? Em que ferramenta e versão?
- Quem usa o CoreMiner precisa criar modelos na própria tela, sem abrir um editor?
