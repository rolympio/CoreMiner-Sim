"""Servidor OPC UA nativo da planta virtual (asyncua, extra opcional ``opc``, versão pinada).

Endpoint de laboratório em loopback, sem segurança (somente 127.0.0.1). Exposição em LAN exige
decisão do mantenedor, SignAndEncrypt, trust list, autenticação e ACL: ``host`` não loopback é
recusado até essa revisão (docs/adr/ADR-004). Escritas passam pela mesma validação do runtime e
voltam com StatusCode por item (nunca Good para valor recusado).

Ponto de extensão dependente da versão: ``AttributeService.write`` (testado com asyncua 3.0.1;
``tests/test_virtual_plant_ua.py`` falha se o contrato interno mudar).
"""

from __future__ import annotations

import asyncio
import contextlib
from datetime import datetime
from typing import Any

from asyncua import Server, ua
from asyncua.common.node import Node
from asyncua.crypto.permission_rules import UserRole
from asyncua.server.address_space import AttributeService

from .engine import BAD, PlantValueError, VirtualPlant
from .protocols import NAMESPACE_URI, endpoint

LOOPBACK = {"127.0.0.1", "::1", "localhost"}
SERVER_NAME = "CoreMiner Virtual Plant (PLANTA VIRTUAL / SIMULADO)"


def _status_for_write_error(exc: Exception) -> int:
    if isinstance(exc, PermissionError):
        return ua.StatusCodes.BadNotWritable
    code = exc.code if isinstance(exc, PlantValueError) else "range"
    return {
        "type": ua.StatusCodes.BadTypeMismatch,
        "fault": ua.StatusCodes.BadDeviceFailure,
    }.get(code, ua.StatusCodes.BadOutOfRange)


class UaPlantServer:
    def __init__(self, plant: VirtualPlant, port: int = 4840, host: str = "127.0.0.1") -> None:
        if host not in LOOPBACK:
            raise ValueError(
                "Binding fora de loopback requer revisão de segurança do mantenedor "
                "(SignAndEncrypt, certificados, autenticação e ACL) — ver ADR-004"
            )
        if not 1024 <= port <= 65535:
            raise ValueError("Porta UA deve estar em 1024–65535")
        self.plant, self.host, self.port = plant, host, port
        self._server = Server()
        self._nodes: dict[str, Node] = {}
        self._ns = 0
        self._by_nodeid: dict[ua.NodeId, str] = {}
        self._published: dict[str, tuple[Any, str, str]] = {}
        self._task: asyncio.Task[None] | None = None
        self._revision = -1

    @property
    def url(self) -> str:
        return endpoint(self.host, self.port)

    async def start(self) -> None:
        server = self._server
        await server.init()
        server.set_endpoint(self.url)
        server.set_server_name(SERVER_NAME)
        server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
        server.set_identity_tokens([ua.AnonymousIdentityToken])
        server.iserver.allow_remote_admin = False  # nenhum cliente externo vira Admin
        self._ns = await server.register_namespace(NAMESPACE_URI)
        root = await server.nodes.objects.add_object_with_id(
            ua.NodeId("CoreMiner", self._ns), ua.QualifiedName("CoreMiner", self._ns)
        )
        folders: dict[str, Node] = {"": root}
        for tag in self.plant.tag_list():
            parts = tag.id.split(".")
            prefix = ""
            for level in parts[:-1]:
                parent = folders[prefix]
                prefix = f"{prefix}.{level}" if prefix else level
                if prefix not in folders:
                    folders[prefix] = await parent.add_object_with_id(
                        ua.NodeId("Folder." + prefix, self._ns),
                        ua.QualifiedName(level, self._ns),
                    )
            nodeid = ua.NodeId(tag.id, self._ns)
            node = await folders[prefix].add_variable_with_id(
                nodeid,
                ua.QualifiedName(parts[-1], self._ns),
                ua.Variant(0.0, ua.VariantType.Double),
            )
            await node.set_read_only()
            if tag.writable:
                await node.set_writable()
            if tag.unit:
                await node.add_property(
                    self._ns,
                    "EngineeringUnits",
                    ua.EUInformation(DisplayName=ua.LocalizedText(tag.unit)),
                )
            if tag.low is not None and tag.high is not None:
                await node.add_property(self._ns, "EURange", ua.Range(Low=tag.low, High=tag.high))
            self._nodes[tag.id] = node
            self._by_nodeid[nodeid] = tag.id
        await self._install_write_service()
        await self.publish(force=True)
        await server.start()
        self._task = asyncio.create_task(self._loop())

    async def _install_write_service(self) -> None:
        owner = self
        aspace = self._server.iserver.aspace

        class PlantAttributes(AttributeService):
            async def write(
                self, params: ua.WriteParameters, user: Any = None
            ) -> list[ua.StatusCode]:
                if user is None or user.role == UserRole.Admin:
                    # Somente o servidor (sessão interna) é Admin; clientes nunca são.
                    return (
                        await super().write(params, user) if user else await super().write(params)
                    )
                results: list[ua.StatusCode] = []
                for item in params.NodesToWrite:
                    results.append(await owner._write_one(item))
                return results

        self._server.iserver.attribute_service = PlantAttributes(aspace)

    async def _write_one(self, item: ua.WriteValue) -> ua.StatusCode:
        tag_id = self._by_nodeid.get(item.NodeId)
        if tag_id is None or item.AttributeId != ua.AttributeIds.Value:
            return ua.StatusCode(ua.StatusCodes.BadNotWritable)
        if item.IndexRange:
            return ua.StatusCode(ua.StatusCodes.BadIndexRangeInvalid)
        value = item.Value.Value
        if value is None or value.is_array or value.VariantType != ua.VariantType.Double:
            return ua.StatusCode(ua.StatusCodes.BadTypeMismatch)
        if item.Value.StatusCode is not None and item.Value.StatusCode.is_bad():
            return ua.StatusCode(ua.StatusCodes.BadInvalidArgument)
        try:
            # fora do event loop: o solver roda sob o lock da planta e não pode travar o UA
            await asyncio.to_thread(self.plant.write, tag_id, value.Value, "ua")
        except (PermissionError, ValueError) as exc:
            return ua.StatusCode(_status_for_write_error(exc))
        await self.publish()
        return ua.StatusCode(ua.StatusCodes.Good)

    def _data_value(self, row: dict[str, Any], error: str | None) -> ua.DataValue:
        good = row["quality"] != BAD and row["value"] is not None
        code = ua.StatusCodes.Good
        if not good:
            code = ua.StatusCodes.BadDeviceFailure if error else ua.StatusCodes.BadSensorFailure
        stamp = row["timestamp"]
        return ua.DataValue(
            Value=ua.Variant(row["value"] if good else None, ua.VariantType.Double)
            if good
            else ua.Variant(None, ua.VariantType.Null),
            StatusCode=ua.StatusCode(code),
            SourceTimestamp=datetime.fromisoformat(stamp) if stamp else None,
        )

    async def publish(self, force: bool = False) -> None:
        snapshot = await asyncio.to_thread(self.plant.snapshot)
        if not force and snapshot["revision"] == self._revision:
            return
        self._revision = snapshot["revision"]
        aspace = self._server.iserver.aspace
        for row in snapshot["tags"]:
            node = self._nodes.get(row["id"])
            if node is None:
                continue
            key = (row["value"], row["quality"], row["timestamp"])
            if self._published.get(row["id"]) == key:
                continue
            self._published[row["id"]] = key
            await aspace.write_attribute_value(
                node.nodeid, ua.AttributeIds.Value, self._data_value(row, snapshot["error"])
            )

    async def _loop(self) -> None:
        while True:
            await asyncio.sleep(0.1)
            await self.publish()

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        await self._server.stop()
