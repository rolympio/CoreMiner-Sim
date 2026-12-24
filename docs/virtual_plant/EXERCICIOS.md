# Exercícios de controle externo (planta virtual, dados sintéticos)

> PLANTA VIRTUAL / SIMULADO — não validado com dados industriais reais.

Cada exercício liga um controlador **externo** (CLP/softPLC, MATLAB, Python, SCADA) por OPC UA ou OPC DA. O controlador lê
`.PV` (instrumento com ruído/atraso) e escreve `.SP` (atuador). O estado físico verdadeiro `.TRUE` serve só para avaliar.

| Exemplo | Circuito | Manipulada (SP) | Controlada (PV) |
|---|---|---|---|
| Moagem fechada | `examples/virtual_plant/moagem-fechada.project.json` | `Feed.misturador.first.Solids.SP` (t/h) | `Stream.ciclone.overflow.solids_tph.PV` |
| Concentração (minério de ferro) | `concentracao-minerio-de-ferro.project.json` | `Feed.<unidade>.<porta>.Solids.SP` | `Stream.<unidade>.<porta>.fe_percent.PV` |
| Pelotamento | `pelotamento.project.json` | `Feed.<unidade>.<porta>.Water.SP` | indicadores do disco (`Indicator.…​.PV`) |

(`<unidade>`/`<porta>` aparecem na tabela de tags da aba.)

## 1. PI com cliente Python via OPC UA (pronto)

`uv run python scripts/virtual_plant/pid_demo.py` — identifica ganho/τ por degrau, sintoniza por IMC (λ = 2τ), fecha a malha
via OPC UA e grava `docs/virtual_plant/evidence/pid-demo.{json,svg}` (rise, overshoot, IAE sobre o estado físico).

## 2. Esqueleto de controlador (UA, `asyncua`)

```python
async with Client("opc.tcp://127.0.0.1:4840/CoreMiner/VirtualPlant") as c:
    ns = await c.get_namespace_index("urn:coreminer:virtual-plant:1")
    pv, sp = (c.get_node(ua.NodeId(t, ns)) for t in (PV_TAG, SP_TAG))
    while True:
        e = setpoint - await pv.read_value()
        await sp.write_attribute(ua.AttributeIds.Value,
                                 ua.DataValue(ua.Variant(u(e), ua.VariantType.Double)))
```

## 3. DA (MATLAB OPC Toolbox / OpenOPC / SCADA)

Servidor `CoreMiner.VirtualPlant.DA.1`; ItemIDs = ids de tag. Agrupe `PV` e `SP` num grupo de 500 ms. Escritas recusadas
retornam `OPC_E_RANGE`/`OPC_E_BADRIGHTS`; **trate o código de retorno** (a planta não corrige silenciosamente).

## 4. Para MPC/RL/fuzzy

Leia vários `.PV`, escreva vários `.SP`; use a velocidade 10× só se os *overruns* da aba permanecerem em zero. Perturbações:
`disturbance_relative` (alimentação), eventos agendados e falhas de instrumento (`bias`, `drift`, `stuck`, `dropout`, `delay`, `quantum`)
na configuração. Resultados dependem de hipóteses classe D — não use para dimensionar controle de planta real sem validação.
