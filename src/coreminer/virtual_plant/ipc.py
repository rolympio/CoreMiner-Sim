"""IPC local (não é OPC) entre o runtime e o servidor OPC DA nativo (processo COM do CoreMiner).

Contrato v1: HTTP em 127.0.0.1, porta efêmera, ``Authorization: Bearer <token>`` aleatório por
sessão, entregue ao processo auxiliar por variável de ambiente (ou, na ativação COM por um
cliente DA, pelo arquivo ``ipc.json`` do usuário, validado por PID). O token nunca é servido em
páginas, nem registrado em log. O DA lê/escreve o runtime diretamente — nunca consulta o UA.
Rotas: GET /v1/snapshot, POST /v1/write {"id","value"}, GET /v1/status.
"""

from __future__ import annotations

import hmac
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any, cast

from .engine import PlantValueError
from .runtime import Runtime

CONTRACT_VERSION = 1
MAX_BODY = 4096


def _handler(runtime: Runtime, secret: str) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        timeout = 5  # cliente local que abre a conexão e não envia nada não prende a thread

        def log_message(self, format: str, *args: Any) -> None:
            return  # não registrar token nem valores de processo

        def _json(self, status: int, data: dict[str, Any]) -> None:
            body = json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self) -> bool:
            host = f"127.0.0.1:{cast(ThreadingHTTPServer, self.server).server_port}"
            if self.headers.get("Host") != host or self.headers.get("Origin"):
                self._json(403, {"error": "Acesso local somente"})
                return False
            auth = self.headers.get("Authorization", "")
            if not hmac.compare_digest(auth.encode(), f"Bearer {secret}".encode()):
                self._json(401, {"error": "Não autorizado"})
                return False
            return True

        def do_GET(self) -> None:
            if not self._allowed():
                return
            if self.path == "/v1/snapshot":
                self._json(200, {"contract": CONTRACT_VERSION, **runtime.plant.snapshot()})
            elif self.path == "/v1/status":
                self._json(200, {"contract": CONTRACT_VERSION, **runtime.status()})
            else:
                self._json(404, {"error": "Rota não encontrada"})

        def do_POST(self) -> None:
            if not self._allowed():
                return
            if self.path != "/v1/write":
                self._json(404, {"error": "Rota não encontrada"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY:
                    raise ValueError("Corpo ausente ou acima do limite")
                body = json.loads(self.rfile.read(length))
                runtime.plant.write(body["id"], body["value"], source="da")
            except PermissionError as exc:
                self._json(403, {"error": str(exc), "code": "not_writable"})
            except PlantValueError as exc:
                self._json(400, {"error": str(exc), "code": exc.code})
            except (TypeError, KeyError, ValueError, json.JSONDecodeError) as exc:
                self._json(400, {"error": str(exc), "code": "invalid"})
            else:
                self._json(200, {"ok": True})

    return Handler


class IpcServer:
    def __init__(self, runtime: Runtime) -> None:
        self.token = secrets.token_urlsafe(32)
        self._http = ThreadingHTTPServer(("127.0.0.1", 0), _handler(runtime, self.token))
        self._http.daemon_threads = True
        self._thread = Thread(target=self._http.serve_forever, name="CoreMinerIPC", daemon=True)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self._http.server_port}"

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._http.shutdown()
        self._http.server_close()
        self._thread.join(timeout=5)
