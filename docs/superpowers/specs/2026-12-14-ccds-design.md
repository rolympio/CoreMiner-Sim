# CoreMiner Circuit Design Studio (CCDS): design da primeira etapa

Data: 2026-12-14. Origem: Prompt Master do dono (seções 1 a 50). Este documento cobre só a **Etapa 1**; o resto fica em specs próprias.

## Intenção

Fazer o CoreMiner Sim resolver o problema inverso: dado alimentação, produto desejado e objetivos, propor e dimensionar um circuito, e entregá-lo à aba de simulação já existente. A IA explica e pesquisa; quem calcula é o motor científico, auditável e reproduzível.

## Decomposição (um projeto por vez, cada um com seu spec e plano)

1. **Etapa 1 (este doc):** projeto inverso de cominuição, circuito fechado de moagem com ciclones, mais a segunda aba.
2. Síntese de topologias e concentração (flotação, magnética, gravítica).
3. Catálogo comercial verificável e custos (CAPEX/OPEX).
4. IA: AI Engineer, base de conhecimento (RAG), modelos substitutos, active learning.
5. Academy: 40 exemplos, manual, vídeos, livro, skills.

## Abordagens consideradas

- **A (escolhida): simulador no laço, com topologias-modelo.** Otimizador numérico (SciPy) varia tamanhos e condições; cada avaliação roda o solver que já existe. Topologia fixa nesta etapa (moinho, caixa, ciclone, reciclo).
  Prós: nenhum motor paralelo; todo resultado é confirmado pelo solver; entrega valor rápido. Contras: não descobre topologias novas.
- B: gramática de processos e busca em grafos desde já. Mais ambiciosa, mas sem motor de dimensionamento validado por baixo ela gera circuitos que não se pode avaliar. Fica para a Etapa 2.
- C: IA primeiro (substituto ou GNN). Precisa de simulações validadas para treinar; descartada como ponto de partida.

## Metas

- Entrada: alimentação (granulometria completa por tabela/CSV/Excel, capacidade, densidade, Bond Wi) e alvo (P80, e passante em uma peneira).
- Saída: moinho (diâmetro, comprimento, potência, enchimento, velocidade crítica), bateria de ciclones (número, diâmetro, apex, vortex, pressão) e condições operacionais, com a simulação convergida, a carga circulante e a energia específica.
- Exportar o circuito para a aba "Process Simulation", editável e simulável.
- Diagnóstico de inviabilidade quando o alvo for incompatível (quais restrições conflitam e o que relaxar).
- Memória de cálculo reproduzível (versão, commit, tolerâncias, sementes).
- Segunda aba "Circuit Design & Optimization" mínima, sobre a mesma API.

## Não metas (desta etapa)

Flotação, separação magnética, gravítica, desaguamento; catálogo de fabricantes e custos; pesquisa bibliográfica automática; IA e RAG; modelos substitutos; vídeos e livro.

## Antimetas

- Aparentar validação que não existe: nenhum resultado é apresentado como validado em planta. Cada propriedade carrega sua origem (A a E, seção 7 do Prompt Master) e os modelos sem validação aparecem como experimentais.
- Duas fontes de verdade para o cálculo. O dimensionamento só chama o solver existente.
- Inventar referências, catálogos ou parâmetros.
- Aceitar solução cuja simulação não convergiu ou que viola especificação obrigatória.

## Restrições

- Branch `feature/circuit-design-studio`; nada de merge, release ou publicação sem autorização.
- Funcionamento offline e sem serviço pago.
- Regra de arquitetura mantida: núcleo sem importar FastAPI; cálculo só no núcleo; interface só edita e mostra.
- Dependências novas só com justificativa (licença, compatibilidade, ganho); começa com SciPy, que já está no projeto.
- Preservar integralmente as funções atuais e os 28 testes existentes.

## Decisões de método (minhas, para você conferir)

- Otimização operacional com `scipy.optimize` (evolução diferencial para a busca global, `minimize` para o refino); sem Pyomo/pymoo agora.
- Moinho: energia pela lei de Bond só para a potência e a verificação independente; a granulometria de saída vem do modelo de balanço populacional já presente no simulador. Bond sozinho não prevê a distribuição.
- Hidrociclone: modelo de Plitt já calibrável no projeto.
- Tolerâncias dos testes justificadas por modelo e registradas.

## Critérios de aceitação da Etapa 1

1. Caso de moagem e classificação: dado P80 alvo, retorna dimensionamento que, simulado, atinge o alvo dentro da tolerância declarada.
2. A potência bate com o cálculo manual de Bond (resolução passo a passo no teste).
3. Caso de inviabilidade é rejeitado com diagnóstico das restrições ativas.
4. Caso de dados incompletos: lista o que falta e marca a origem E/D dos valores assumidos.
5. Mesma entrada e mesma semente dão a mesma saída (reprodutibilidade).
6. Conservação de massa e de água verificada em todas as soluções.
7. O circuito exportado abre e simula na aba 1 com o mesmo resultado.
8. Testes antigos continuam passando; CI verde.

## Deixado para quem for construir

Formato exato do contrato da API, a esquema de unidades de entrada, o layout da segunda aba, a escolha de funções objetivo na etapa (energia, recuperação de capacidade) e os limites numéricos de cada restrição.
