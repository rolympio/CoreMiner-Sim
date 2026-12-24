import asyncio
import math
from collections.abc import Awaitable

import pytest

pytest.importorskip("asyncua")
from asyncua import Client, ua

from coreminer.example import example_project
from coreminer.virtual_plant import Settings, VirtualPlant
from coreminer.virtual_plant.opc_ua import NAMESPACE_URI, UaPlantServer

SP = "Feed.misturador.first.Solids.SP"
ACT = "Feed.misturador.first.Solids.ACT"
PV = "Stream.ciclone.overflow.solids_tph.PV"
PORT = 48401


def run[T](coro: Awaitable[T]) -> T:
    return asyncio.run(asyncio.wait_for(coro, 60))


def test_lan_binding_refused() -> None:
    plant = VirtualPlant(example_project())
    with pytest.raises(ValueError, match="revisão de segurança"):
        UaPlantServer(plant, host="0.0.0.0")  # noqa: S104


def test_browse_read_write_status_codes_and_subscription() -> None:
    plant = VirtualPlant(example_project(), Settings(sensor_noise_relative=0))

    async def scenario() -> None:
        server = UaPlantServer(plant, PORT)
        await server.start()
        try:
            async with Client(server.url) as client:
                ns = await client.get_namespace_index(NAMESPACE_URI)
                node = client.get_node(ua.NodeId(SP, ns))
                assert await node.read_value() == 100
                value = await node.read_data_value()
                assert value.StatusCode.is_good()
                assert value.SourceTimestamp is not None
                # hierarquia navegável
                root = client.get_node(ua.NodeId("CoreMiner", ns))
                names = {(await n.read_browse_name()).Name for n in await root.get_children()}
                assert {"Feed", "Stream", "Simulation"} <= names
                # unidade e faixa publicadas
                props = {(await p.read_browse_name()).Name for p in await node.get_properties()}
                assert {"EngineeringUnits", "EURange"} <= props
                # escrita legal reflete no runtime
                await node.write_attribute(
                    ua.AttributeIds.Value, ua.DataValue(ua.Variant(130.0, ua.VariantType.Double))
                )
                assert plant.read(SP)[1].value == 130
                assert plant.write_log()[-1].source == "ua"
                # recusas por item, com StatusCode correto
                bad = {
                    "range": (
                        SP,
                        ua.Variant(9999.0, ua.VariantType.Double),
                        ua.StatusCodes.BadOutOfRange,
                    ),
                    "nan": (
                        SP,
                        ua.Variant(math.nan, ua.VariantType.Double),
                        ua.StatusCodes.BadOutOfRange,
                    ),
                    "type": (
                        SP,
                        ua.Variant("x", ua.VariantType.String),
                        ua.StatusCodes.BadTypeMismatch,
                    ),
                    "ro": (
                        PV,
                        ua.Variant(1.0, ua.VariantType.Double),
                        ua.StatusCodes.BadNotWritable,
                    ),
                }
                for name, (tag, variant, code) in bad.items():
                    target = client.get_node(ua.NodeId(tag, ns))
                    with pytest.raises(ua.UaStatusCodeError) as caught:
                        await target.write_attribute(ua.AttributeIds.Value, ua.DataValue(variant))
                    assert caught.value.code == code, name
                assert plant.read(SP)[1].value == 130
                # subscription recebe a mudança física após passos
                seen: list[float] = []

                class Handler:
                    def datachange_notification(
                        self, node: object, val: float, data: object
                    ) -> None:
                        seen.append(val)

                sub = await client.create_subscription(50, Handler())
                await sub.subscribe_data_change(client.get_node(ua.NodeId(ACT, ns)))
                await asyncio.sleep(0.3)
                for _ in range(3):
                    plant.step()
                await asyncio.sleep(0.6)
                assert seen[-1] > seen[0]
                await sub.delete()
        finally:
            await server.stop()

    run(scenario())


def test_bad_quality_is_not_good_after_solver_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    plant = VirtualPlant(example_project())

    async def scenario() -> None:
        server = UaPlantServer(plant, PORT + 1)
        await server.start()
        try:
            monkeypatch.setattr(
                VirtualPlant,
                "_solve",
                staticmethod(lambda _p: (_ for _ in ()).throw(ValueError("falha injetada"))),
            )
            with pytest.raises(RuntimeError, match="falha"):
                plant.step()
            await asyncio.sleep(0.4)
            async with Client(server.url) as client:
                ns = await client.get_namespace_index(NAMESPACE_URI)
                dv = await client.get_node(ua.NodeId(PV, ns)).read_data_value(
                    raise_on_bad_status=False
                )
                assert dv.StatusCode.value == ua.StatusCodes.BadDeviceFailure
                assert dv.Value.Value is None
        finally:
            await server.stop()

    run(scenario())


def test_port_released_after_stop() -> None:
    import socket

    plant = VirtualPlant(example_project())

    async def scenario() -> None:
        server = UaPlantServer(plant, PORT + 2)
        await server.start()
        await server.stop()

    run(scenario())
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", PORT + 2))
