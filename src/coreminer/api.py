"""API HTTP local. Camada fina: o cálculo fica no núcleo, nunca aqui."""

from importlib.metadata import version

from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel

app = FastAPI(title="CoreMiner Sim", version=version("coreminer"))
# Sem autenticação: só atende a máquina local (o filtro de Host barra DNS rebinding).
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


class Health(BaseModel):
    status: str
    version: str


@app.get("/api/health")
def health() -> Health:
    return Health(status="ok", version=app.version)
