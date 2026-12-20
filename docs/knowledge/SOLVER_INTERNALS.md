---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Funcionamento Interno do Solver, Calibração e Otimização (CCDS)

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `src/coreminer/solver/circuit.py`, `src/coreminer/solver/fixed_point.py`, `src/coreminer/project.py`, `src/coreminer/calibration.py`, `src/coreminer/design/*.py`, `scripts/bench_search_methods.py`, `tests/test_circuit.py`, `tests/test_fixed_point.py`, execução real em 2026-12-20.

---

## 1. Fluxo Computacional do Solver Sequencial Modular

> Não existe classe `Circuit`. O solver é funcional: `solve_circuit()` (`src/coreminer/solver/circuit.py:112-208`) e `solve_fixed_point()` (`src/coreminer/solver/fixed_point.py:24-85`), chamados por `project.solve()` (`project.py:184`) e `project.simulate()` (`project.py:238`).

```mermaid
sequenceDiagram
  autonumber
  participant Caller as API / CLI / MCP / Design
  participant Proj as project.simulate()
  participant Circ as solver.solve_circuit()
  participant FP as solver.solve_fixed_point()
  participant Unit as Equipment.calculate()

  Caller->>Proj: Project (JSON validado por Pydantic)
  Proj->>Proj: build_units() + SizeGrid + Species + feeds
  Proj->>Circ: solve_circuit(units, connections, feeds)
  Circ->>Circ: _validate() (portas, sem fan-out, base comum)
  Circ->>Circ: _tears() (DFS back-edges) + TopologicalSorter(forward)
  alt Há correntes de rasgo (tears != empty)
    Circ->>FP: solve_fixed_point(mapping, x0=zeros, rtol=1e-9, atol=1e-11, max_iter=1000)
    loop Até convergência ou max_iterations
      FP->>Circ: mapping(x) -> evaluate(x)
      loop uid em ordem topológica
        Circ->>Unit: unit.calculate(inputs)
        Unit-->>Circ: dict[port, Stream]
      end
      Circ-->>FP: vetor concatenado F(x) dos tears
      FP->>FP: Checa |f-x| <= atol + rtol*max(|x|,|f|); atualiza x (amortecido / Wegstein)
    end
    FP-->>Circ: FixedPointResult(values, iterations, residual_history)
  end
  Circ->>Circ: evaluate(x_final) -> streams, unit_inputs, products
  Circ->>Circ: Calcula unit_residuals e global_residual (feeds - products)
  alt global_residual.max_abs > allowed
    Circ-->>Proj: raise UnitError(worst_unit, "Balanço global não fecha")
  end
  Circ-->>Proj: CircuitResult
  Proj->>Proj: _add_grades() + indicators() + warnings() + _inert() + version/sha256 + example_units
  Proj-->>Caller: SimulationResult
```

---

## 2. Etapas Detalhadas de `solve_circuit` (`src/coreminer/solver/circuit.py`)

### 2.1 Validação Topológica (`_validate`, L67–88)
1. Confirma que todas as portas `source` existem em `unit.outputs` e `target` em `unit.inputs`.
2. **Proíbe fan-out direto:** cada saída admite no máximo uma conexão (`use um divisor`).
3. **Cobertura exata de entradas:** cada porta de entrada de cada equipamento deve receber exatamente uma conexão ou uma alimentação externa (`feeds`), listando portas faltantes em caso de erro.
4. **Base física única:** todas as alimentações devem compartilhar exatamente o mesmo `SizeGrid` e a mesma tupla `species`.

### 2.2 Detecção de Ciclos e Ordenação (`_tears`, L90–109 e L125–132)
- `_tears()` executa uma **busca em profundidade (DFS)** marcando nós atualmente na pilha (`state[u] = True`). Qualquer aresta apontando para um nó com `state[target] == True` é classificada como corrente de rasgo (*tear stream*).
- **Observação crítica:** não usa Tarjan/SCC nem busca o *minimum feedback arc set*; a escolha das correntes de rasgo depende da ordem de `units` e `connections`.
- As arestas restantes (`forward`) formam um DAG cuja ordem de avaliação é gerada por `graphlib.TopologicalSorter(...).static_order()`.

### 2.3 Vetor de Estado e Inicialização (L122–165)
- Cada *tear stream* ocupa `size = n_classes * n_species + 1` posições em `x` (matriz de sólidos achatada + escalar de água).
- **Inicialização:** `x = np.zeros(len(tears) * size)` — todos os reciclos iniciam com vazão nula (`0 t/h`).

### 2.4 Aceleração de Wegstein (`src/coreminer/solver/fixed_point.py:24-85`)
- **Parâmetros usados por `solve_circuit`:** `tolerance = 1e-11`, `relative_tolerance = 1e-9`, `max_iterations = 1000`, `damping = 0.5`, `use_wegstein = True`.
- **Critério de parada (L53–58):** convergência componente a componente quando:
  $$|f_k - x_k| \le \text{atol} + \text{rtol} \cdot \max(|x_k|, |f_k|) \quad \forall k$$
  O histórico `residual_history` registra $\max_k |f_k - x_k|$ em cada iteração.
- **Iteração 1 (ou fallback):** substituição sucessiva amortecida:
  $$x_{\text{step}} = x + \alpha (f - x), \qquad \alpha = 0.5$$
- **Iterações $\ge 2$ (`_wegstein`, L75–85):** componente a componente, com $\Delta x = x - x_0$:
  1. Exige $|\Delta x| \ge 10^{-12}$.
  2. Inclinação local $s = (f - f_0)/(x - x_0)$.
  3. Aceita apenas se $s \in [-5, 1)$, saturando $s \leftarrow \min(s, 0.99)$ (equivalente a fator $w = 1/(1-s) \in [1/6, 100]$).
  4. Extrapolação: $x_{\text{acc}} = (f - s\,x)/(1 - s)$.
  5. **Salvaguarda sem `clip(0)`:** aceita $x_{\text{acc}}$ somente se $0 \le x_{\text{acc}} \le \max(1.0,\; 10\max(x, f))$; caso contrário, cai componente a componente para $x_{\text{step}}$ amortecido (que preserva $x \ge 0$ por convexidade).
- **Falha de convergência:** após `max_iterations`, levanta `ConvergenceError` (subclasse de `RuntimeError`), enriquecido em `circuit.py:176-182` com os laços fechados (`source.unit → target.unit`).

### 2.5 Resíduos e Conservação de Massa (L184–205)
- Após convergir, executa uma última passada `evaluate(x)` — a porta de origem do rasgo guarda o valor recalculado `F(x)`, enquanto a entrada a jusante usou `x`.
- `Residual(solids_by_species_tph, water_tph)` mede `entradas - saídas` (t/h), por equipamento (`unit_residuals`) e global (`feeds - products`, onde `products` são saídas não conectadas).
- **Recusa automática de desbalanço:** se `global_residual.max_abs > allowed`, onde:
  $$\text{allowed} = (\text{atol} + \text{rtol}\cdot\max|x|)\cdot\max(1, \text{len}(x)) + 10^{-9}\sum_{s \in \text{feeds}} (m_{\text{sólidos},s} + m_{\text{água},s})$$
  o solver levanta **`UnitError(worst_unit, "Balanço global não fecha: ...")`**, atribuindo o erro ao equipamento com maior `unit_residual.max_abs`.

---

## 3. Calibração de Hidrociclones Plitt (`src/coreminer/calibration.py`)

- **Algoritmo (`fit_plitt_factors`, L38–80):** `scipy.optimize.least_squares` (Trust Region Reflective `trf`) não ponderado, operando em espaço logarítmico $u_i = \ln(F_i)$ com limites rígidos $F_i \in [0.05,\; 20.0]$.
- **Fatores ajustados:** `d50_factor` (F1), `split_factor` (F2), `sharpness_factor` (F3) e opcionalmente `pressure_factor` (F4) quando `pressure_kpa` é informada.
- **Equipamentos aceitos (`calibrate_cyclone`, L91–159):** `PlittCyclone` e `CycloneBattery` (divide a alimentação por `units_in_parallel`, ajusta o ciclone unitário e preserva `units_in_parallel`).
- **Guardrails:** recusa a calibração se o RMS da passante do underflow piorar (`after > before + 1e-6`); emite aviso se qualquer fator sair da faixa indicativa `[0.2, 5.0]`.
- **Limitações:** usa a alimentação calculada pelo modelo anterior em **circuito aberto** (em circuito fechado exige re-simulação manual posterior), não faz reconciliação de dados e não estima covariância/incerteza dos fatores.

---

## 4. CoreMiner Circuit Design Studio — CCDS Etapa 1 (`src/coreminer/design/`)

### 4.1 Arquitetura do Projeto Inverso (`optimize.py`)
Topologia fixa de moagem fechada (`design/circuit.py`): `misturador (core.mixer)` → `moinho (grinding.ball_mill_hf)` → `caixa (core.mixer + diluição)` → `ciclone` (`partition_cyclone` na busca; `classification.cyclone_battery` na confirmação) com reciclo do `underflow` para `misturador.second`.

**Pipeline em 5 passos (`design_grinding`, `optimize.py:316-512`):**
1. **Pré-checagens sem simular:** rejeita `FEED_OFF_GRID` ($F_{80}$ fora da malha), `TARGET_BELOW_GRID` ($P_{80}^*$ abaixo da menor abertura) ou devolve `no_grinding_needed` ($F_{80} \le P_{80}^*$).
2. **Busca global em 3 variáveis:** `power_kw` $\in [\min(1.8 F, 0.5 P_{\max}), P_{\max}]$ (padrão $P_{\max}=18 F$), `d50c_um` $\in [0.5, 3.0]\cdot P_{80}^*$, `cyclone_feed_solids_percent` $\in [30, 60]\%$, usando `PartitionCyclone` ($m=2$, $R_w=0.2$) e checagem analítica de diluição.
   - **5 métodos (`design/search.py`):** `differential_evolution` (padrão), `direct` (determinístico), `shgo` (determinístico), `dual_annealing` e `bayesian` (GP Matérn 5/2 + LHS + Expected Improvement, experimental e ~8× mais lento em 624 avaliações).
   - Orçamento padrão: $N = 8 \times 3 \times (25+1) = 624$ avaliações.
3. **Refino 1D (`_refine`):** `brentq` na potência em torno do candidato mais barato.
4. **Confirmação física com bateria Plitt (`_confirm`):** testa até 6 potências espaçadas em 5%, dimensiona bateria via `size_cyclone_battery` (`design/cyclone.py`, `1..40` ciclones, banda `50–150 kPa`, +1 reserva), re-simula no solver oficial e corrige `d50c` em até 8 passos secantes log-log dentro do teto `max_confirm_simulations` (padrão 120).
5. **Dimensionamento do moinho (`design/mill.py`), completude (`completeness.py`) e memória de cálculo (`memory.py`):**
   - Potência de Bond na forma de Austin (1990, Eq. 6), $D \le 6.0\text{ m}$, $L/D=1.5$, $J=0.35$, $\phi_c=0.75$, $\rho_b=7.8\text{ t/m}^3$; verificação independente via Lei de Bond (`design/energy.py`).
   - Gera 10 códigos estruturados de diagnóstico em caso de inviabilidade (`design/diagnose.py`) e JSON auditável completo (`calc_memory`).
