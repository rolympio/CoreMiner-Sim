# Verificação da auditoria de 2026-12-08

Auditoria: "Auditoria 360° do CoreMiner Sim" (Manus AI), sobre o commit `22347da`. Os arquivos da auditoria não estão neste repositório.

Os itens abaixo foram **reproduzidos executando o código** (com os PRs até o #18 e os modelos do usuário). Os demais não foram verificados.

| Item | Achado | Reproduzido? | Situação |
|---|---|---|---|
| P-001 | Britador inerte sem aviso (P80 1319 µm entra e sai) | Sim | **Corrigido:** aviso para britagem/moagem sem efeito e classificador que não separa |
| P-002 | Calibração apresenta fatores implausíveis como sucesso (F3 = 20) | Sim; o "desvio piorou" do relato não se repetiu aqui | **Corrigido em parte:** recusa piora; avisa fora de 0,2 a 5. Identificabilidade segue sem tratamento |
| P-003 | Sólido negativo era reportado como erro de formato; reciclo sem saída falava só em Wegstein | Sim. "Projeto sem alimentação" já nomeava as portas. A malha de duas peneiras convergiu aqui | **Corrigido** para os dois casos reproduzidos |
| P-004 | Nenhuma validação externa | Sim, por inspeção | **Aberto:** exige dados de planta ou referências numéricas |
| P-005 | P80 aparece como "—" abaixo da malha | Sim | **Corrigido na tela:** mostra "< menor peneira". Sem extrapolar; Excel/CSV continuam vazios |
| P-006 | Indicadores do ciclone sem d50 efetivo | Sim | **Corrigido** (QW-01): `d50 efetivo (µm)`, `Água ao underflow (%)`, `% sólidos` e `Cv` no underflow expostos |
| P-015 | Reciclo sem saída sem diagnóstico | Sim | **Corrigido em parte:** o erro nomeia o laço; não há análise antes de iterar |
| P-017 | Busca de plugins domina o tempo | Sim: 174 a 243 ms | **Corrigido:** 20 a 28 ms. Parte do custo veio do PR #18 |
| P-019 | Versão do modelo não é gravada | Sim | **Corrigido** (QW-04): `UnitSpec.model_version` gravada no JSON com aviso se divergir da instalada |
| P-020 | `format_version` 2 devolve 422 | Sim | **Corrigido** (QW-04): devolve HTTP 400 com mensagem clara informando a versão recebida e a suportada |

## Não verificado

P-007 a P-014, P-016, P-018, P-021 a P-038: são, na maioria, lacunas de funcionalidade ou escolhas de modelo. As que mudariam resultados (P-007, P-009, P-010, P-012, P-013, P-014) dependem de decisão de engenharia.

A auditoria declara não ter testado o executável. Nesta verificação ele foi montado e passou no teste de fumaça, incluindo um modelo do usuário.
