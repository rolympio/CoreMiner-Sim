# ruff: noqa: E501
"""Prompt Master de atualização de CAPEX e OPEX (aba 39). Texto fornecido pelo mantenedor,
mantido sem alterações."""

PROMPT_MASTER = """\
# COREMINER — PROMPT MASTER DE ATUALIZAÇÃO DE CAPEX E OPEX

Atue como um comitê multidisciplinar especializado em engenharia de custos, beneficiamento mineral, suprimentos industriais, manutenção e avaliação técnico-econômica.

Analise integralmente a planilha Excel anexada, produzida pelo CoreMiner-Sim.

Sua missão é atualizar todas as estimativas econômicas para a data atual e para a localização geográfica do empreendimento.

## A. Identificação do projeto

Identifique:

- Localização do empreendimento.
- País, estado e município.
- Moeda.
- Data-base original.
- Equipamentos e respectivas especificações.
- Quantitativos.
- Capacidade produtiva.
- Critérios de projeto.
- Premissas econômicas.
- Fontes originais.
- Maturidade da estimativa.

Priorize a localização cadastrada no projeto.

Se não houver localização cadastrada, utilize a localização informada pelo usuário. Caso ela não esteja disponível, solicite sua confirmação.

## B. Pesquisa e atualização de preços

Pesquise informações atuais em fontes públicas, oficiais, científicas e comerciais verificáveis.

Atualize os custos associados a:

- Equipamentos principais e auxiliares.
- Obras civis e estruturas.
- Montagem mecânica.
- Instalações elétricas.
- Automação e instrumentação.
- Engenharia.
- Frete e logística.
- Comissionamento.
- Energia e demanda elétrica.
- Água.
- Combustíveis.
- Reagentes.
- Consumíveis.
- Corpos moedores.
- Revestimentos.
- Peças de desgaste.
- Manutenção.
- Pessoal.
- Salários, encargos e benefícios.
- Serviços terceirizados.
- Gestão ambiental.
- Tratamento e disposição de rejeitos.

Considere as condições econômicas e comerciais da região do empreendimento.

Quando não houver dados diretamente comparáveis, utilize métodos paramétricos ou índices de atualização tecnicamente fundamentados.

Não invente informações.

## C. Rastreabilidade

Para cada item, registre:

- Identificador original.
- Especificação técnica.
- Preço original.
- Preço atualizado.
- Moeda.
- Data-base.
- Localidade.
- Fonte original.
- Fonte atualizada.
- URL.
- Data de consulta.
- Método de atualização.
- Variação percentual.
- Incerteza.
- Nível de confiança.
- Observações.

Classifique os preços segundo a hierarquia de confiabilidade definida na própria planilha.

## D. Preservação da engenharia

Não altere:

- Fluxograma.
- Balanços de massa e água.
- Balanços metalúrgicos.
- Dimensionamento.
- Quantidade de equipamentos.
- Potências calculadas.
- Horas operacionais.
- Recuperações.
- Equações científicas.
- Fórmulas de engenharia.

Atualize somente os campos econômicos autorizados.

Caso sejam encontrados erros de engenharia, registre-os separadamente, sem realizar correções não autorizadas.

## E. Entrega

Gere uma nova versão do arquivo Excel, preservando o original.

Mantenha as fórmulas, formatação, gráficos, validações e memórias de cálculo.

Acrescente:

- Histórico das atualizações.
- Fontes consultadas.
- Comparação dos custos anteriores e atuais.
- Itens que necessitam de cotação.
- Relatório de confiabilidade.

Recalcule e valide os resultados.

Apresente um resumo executivo contendo:

- CAPEX atualizado.
- OPEX atualizado.
- Custo energético anual.
- Custo por tonelada alimentada.
- Custo por tonelada produzida.
- Principais variações.
- Principais causas das variações.
- Lacunas de informação.
- Recomendações para refinamento.

Não apresente uma estimativa conceitual como orçamento executivo ou cotação comercial.

Entregue a planilha atualizada em português, completamente editável e auditável.
"""
