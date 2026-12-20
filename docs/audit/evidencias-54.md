# Evidências locais para a revisão da issue #54

Base do PR #53 em `eafa88d934f0f77e1bc6f4fcb0a82a01f745086d`. Os resultados abaixo incluem as mudanças locais posteriores a essa base. Não constituem aprovação dos Gates.

## Reprodução no Windows

Na raiz do repositório com o ambiente de desenvolvimento instalado, execute os comandos abaixo.

```powershell
$env:PYTHONUTF8 = '1'
uv run --no-sync ruff check
uv run --no-sync ruff format --check
uv run --no-sync mypy
uv run --no-sync pytest -q
uv run --no-sync pytest -q -m slow --no-cov
uv run --no-sync python integrations/verify_mcp_connection.py
uv run --no-sync python examples/ai/run_all_demos.py --out examples/ai/demos_evidence.json
```

Com as correções de `e65b1ec`, passaram 454 testes padrão e 3 lentos. A cobertura foi de 94% no total e 215/215 linhas em `mcp_server.py`. Ruff verificou a formatação de 172 arquivos e o mypy analisou 95 arquivos. As [20 demonstrações](../../examples/ai/demos_evidence.json) atenderam aos critérios locais.

O [teste MCP](../../integrations/mcp_verification_evidence.json) listou 13 ferramentas em cada transporte. O subprocesso convergiu em 12 iterações com resíduo de 2,21 × 10⁻⁹ t/h. O P80 foi de 106,671556 µm em ambos. O HTTP usou TestClient em memória. A demonstração 19 chama o manipulador JSON-RPC diretamente. Falta validar um cliente externo e registrar a execução em cada plataforma.

## Dependências da decisão

No PR #51, commit `8a9bc7bd131a058f667d95790810d303888276d9`, há 66 arquivos no diff. O arquivo `docs/audit/fase0/simulation_evidence.json` registra seis casos OK, um alerta hidráulico de Plitt, uma falha de convergência intencional e um projeto inverso inviável. O último caso não comprova dimensionamento viável.

Os modelos não foram validados com dados industriais reais de planta. A expressão do comprimento dos cones do SagMill continua pendente de revisão bibliográfica independente. Nenhuma equação foi alterada nesta rodada.

Solicita-se revisão das evidências de segurança e integração após publicação e CI do novo SHA. O parecer sobre a segunda rodada da #52 e a decisão da #54 seguem pendentes.
