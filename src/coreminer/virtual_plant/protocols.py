"""Constantes de protocolo sem dependências opcionais (usadas por serviço, UI e UA)."""

NAMESPACE_URI = "urn:coreminer:virtual-plant:1"
UA_NS_INDEX = 2  # primeiro namespace registrado pelo servidor após os padrões
DA_PROGID = "CoreMiner.VirtualPlant.DA.1"


def endpoint(host: str, port: int) -> str:
    return f"opc.tcp://{host}:{port}/CoreMiner/VirtualPlant"
