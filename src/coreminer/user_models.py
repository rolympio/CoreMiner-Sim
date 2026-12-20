"""Modelos do usuário: cada arquivo .py de uma pasta vira um equipamento.

Guia em docs/modelos_proprios.md. O arquivo é código com acesso total à máquina:
só entra copiado para a pasta, nunca pela API ou por um projeto aberto.
"""

import contextvars
import hashlib
import importlib.util
import os
import re
import sys
import threading
import traceback
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from types import ModuleType
from typing import Any, ClassVar

import numpy as np
from pydantic import Field, create_model

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream

PREFIX = "usuario."
_STREAM_RANGES = ("percentual_solidos", "solidos_tph", "agua_tph", "p80_um")
_folder: Path | None = None
_lock = threading.RLock()
_disabled_ctx: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "coreminer_user_models_disabled", default=False
)


@dataclass(frozen=True)
class LoadError:
    file: str
    message: str


def set_models_dir(folder: Path | None) -> None:
    global _folder
    with _lock:
        _folder = folder
        _load.cache_clear()


def user_models_disabled() -> bool:
    """Kill-switch obrigatório em deployments de rede/MCP/nuvem (bloqueia exec())."""
    if _disabled_ctx.get():
        return True
    flag = os.environ.get("COREMINER_DISABLE_USER_MODELS", "").strip().casefold()
    return flag in {"1", "true", "yes", "on"}


@contextmanager
def disable_user_models() -> Iterator[None]:
    """Desabilita modelos do usuário apenas no escopo atual (sem vazar estado global)."""
    token = _disabled_ctx.set(True)
    try:
        yield
    finally:
        _disabled_ctx.reset(token)


def init_models_dir_from_env() -> None:
    """Em modo dev, permite definir a pasta de modelos via COREMINER_MODELS_DIR."""
    if _folder is not None or user_models_disabled():
        return
    configured = os.environ.get("COREMINER_MODELS_DIR", "").strip()
    if configured:
        set_models_dir(Path(configured))


def reload_models() -> None:
    """Recarrega os arquivos .py da pasta de modelos sem reiniciar o aplicativo."""
    with _lock:
        _load.cache_clear()


def models_dir() -> Path | None:
    return _folder


def _where(error: BaseException, path: Path) -> str:
    lines = [f.lineno for f in traceback.extract_tb(error.__traceback__) if f.filename == str(path)]
    line = f", linha {lines[-1]}" if lines else ""
    return f"{path.name}{line}: {type(error).__name__}: {error}"


def _empty(stream: Stream) -> bool:
    return stream.solids_total_tph == 0 and stream.water_tph == 0


def _view(stream: Stream) -> dict[str, Any]:
    """Cópias simples: o modelo não precisa conhecer as classes do núcleo."""
    return {
        "solidos": stream.solids_tph.copy(),  # [classe, espécie], t/h
        "agua": stream.water_tph,
        "aberturas_um": list(stream.grid.apertures_um),
        "tamanhos_um": stream.grid.representative_um.copy(),
        "especies": [s.id for s in stream.species],
        "densidades": [s.density_t_m3 for s in stream.species],
    }


class UserModel(Equipment[EquipmentParams]):
    module: ClassVar[ModuleType]
    path: ClassVar[Path]
    sha256: ClassVar[str]
    ranges: ClassVar[dict[str, tuple[float, float]]]

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {name: field.default for name, field in cls.Params.model_fields.items()}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        first = inputs[self.inputs[0]]
        # O reciclo começa vazio; assim o modelo não precisa tratar divisão por zero.
        if all(_empty(s) for s in inputs.values()):
            return dict.fromkeys(self.outputs, first)
        try:
            result = self.module.calcular(
                {port: _view(s) for port, s in inputs.items()}, self.params.model_dump()
            )
            if not isinstance(result, dict) or set(result) != set(self.outputs):
                raise ValueError(f"calcular deve devolver as saídas {list(self.outputs)}")
            outputs = {
                port: Stream(first.grid, first.species, solids, float(water))
                for port, (solids, water) in result.items()
            }
        except Exception as error:  # código do usuário pode levantar qualquer coisa
            raise ValueError(_where(error, self.path)) from error
        self._check_balance(inputs, outputs)
        return outputs

    def _check_balance(self, inputs: Mapping[str, Stream], outputs: Mapping[str, Stream]) -> None:
        def total(streams: Mapping[str, Stream]) -> list[float]:
            solids = np.sum([s.solids_by_species_tph for s in streams.values()], axis=0)
            return [*map(float, solids), float(sum(s.water_tph for s in streams.values()))]

        entered, left = total(inputs), total(outputs)
        allowed = 1e-9 + 1e-6 * sum(entered)
        names = [s.id for s in next(iter(inputs.values())).species] + ["água"]
        wrong = [
            f"{name}: entram {a:.6g} t/h e saem {b:.6g} t/h"
            for name, a, b in zip(names, entered, left, strict=True)
            if abs(a - b) > allowed
        ]
        if wrong:
            raise ValueError(f"{self.path.name}: o balanço não fecha. {'; '.join(wrong)}")

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        stream = inputs[self.inputs[0]]
        fraction = stream.solids_mass_fraction
        values: dict[str, float | None] = {
            "percentual_solidos": None if fraction is None else 100 * fraction,
            "solidos_tph": stream.solids_total_tph,
            "agua_tph": stream.water_tph,
            "p80_um": stream.grid.size_at_passing(stream.solids_by_size_tph, 0.8)
            if stream.solids_total_tph > 0
            else None,
            **self.params.model_dump(),
        }
        return [
            f"fora da faixa do modelo: {key} = {value:.4g} (faixa {low:g} a {high:g})"
            for key, (low, high) in self.ranges.items()
            if (value := values[key]) is not None and not low <= value <= high
        ]

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        fn = getattr(self.module, "indicadores", None)
        if not callable(fn) or all(_empty(s) for s in inputs.values()):
            return {}
        try:
            raw = fn({port: _view(s) for port, s in inputs.items()}, self.params.model_dump())
            if not isinstance(raw, dict):
                raise ValueError("indicadores deve devolver um dicionário {nome: valor}")
            result = {str(k): float(v) for k, v in raw.items()}
            if not all(np.isfinite(list(result.values()))):
                raise ValueError("indicadores devolveu valor não numérico ou infinito")
            return result
        except Exception as error:
            raise ValueError(_where(error, self.path)) from error


def _ports(module: ModuleType, name: str, default: list[str] | None) -> tuple[str, ...]:
    ports = getattr(module, name, default)
    if (
        not isinstance(ports, list | tuple)
        or not ports
        or not all(isinstance(p, str) and p for p in ports)
        or len(set(ports)) != len(ports)
    ):
        raise ValueError(f"{name} deve ser uma lista de nomes diferentes")
    return tuple(ports)


def _params(module: ModuleType) -> type[EquipmentParams]:
    fields: dict[str, Any] = {}
    for name, spec in getattr(module, "PARAMETROS", {}).items():
        if not name.isidentifier() or name.startswith(("_", "model_")):
            raise ValueError(f"PARAMETROS: nome inválido {name!r}")
        if not spec.get("unidade") or not spec.get("descricao"):
            raise ValueError(f"PARAMETROS[{name!r}]: informe padrao, unidade e descricao")
        fields[name] = (
            float,
            Field(
                default=float(spec["padrao"]),
                description=spec["descricao"],
                json_schema_extra={"unit": spec["unidade"]},
            ),
        )
    model: type[EquipmentParams] = create_model("UserParams", __base__=EquipmentParams, **fields)
    return model


def load_file(path: Path) -> type[UserModel]:
    """Executa o arquivo e monta o equipamento. Levanta se o arquivo não serve."""
    if user_models_disabled():
        raise RuntimeError(
            "Modelos personalizados do usuário estão desabilitados neste modo de segurança."
        )
    if not re.fullmatch(r"[a-z0-9_]+", path.stem):
        raise ValueError("Use só letras minúsculas, números e _ no nome do arquivo")
    source = path.read_bytes()
    # Nome próprio: um arquivo chamado numpy.py não pode se passar pela biblioteca.
    spec = importlib.util.spec_from_file_location(f"coreminer_usuario_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise ValueError("Não é um arquivo Python")
    module = importlib.util.module_from_spec(spec)
    # Registrado antes de rodar: dataclass e pickle procuram o módulo pelo nome.
    sys.modules[spec.name] = module
    try:
        # compile direto: não grava __pycache__ na pasta do usuário.
        exec(compile(source, str(path), "exec"), module.__dict__)  # noqa: S102
        if not callable(getattr(module, "calcular", None)):
            raise ValueError("Defina a função calcular(entradas, p)")
        params = _params(module)
        ranges = {
            key: (float(low), float(high))
            for key, (low, high) in getattr(module, "FAIXAS", {}).items()
        }
        unknown = set(ranges) - set(_STREAM_RANGES) - set(params.model_fields)
        if unknown:
            raise ValueError(
                f"FAIXAS desconhecidas: {sorted(unknown)}. Use {list(_STREAM_RANGES)} "
                "ou nomes de parâmetros"
            )
    except BaseException:
        sys.modules.pop(spec.name, None)
        raise
    attributes = {
        "type_id": f"{PREFIX}{path.stem}",
        "version": str(getattr(module, "VERSAO", "1")),
        "name": str(getattr(module, "NOME", path.stem)),
        "inputs": _ports(module, "ENTRADAS", ["feed"]),
        "outputs": _ports(module, "SAIDAS", None),
        "Params": params,
        "module": module,
        "path": path,
        "sha256": hashlib.sha256(source).hexdigest(),
        "ranges": ranges,
    }
    return type(path.stem, (UserModel,), attributes)


@cache
def _load() -> tuple[dict[str, type[UserModel]], tuple[LoadError, ...]]:
    found: dict[str, type[UserModel]] = {}
    errors: list[LoadError] = []
    if _folder is not None and _folder.is_dir():
        for path in sorted(_folder.glob("*.py")):
            if path.name.startswith("_"):
                continue
            try:
                cls = load_file(path)
            except (Exception, SystemExit) as error:  # um arquivo ruim não derruba o programa
                errors.append(LoadError(path.name, _where(error, path)))
            else:
                found[cls.type_id] = cls
    return found, tuple(errors)


def user_models() -> dict[str, type[UserModel]]:
    """Devolve os modelos do usuário carregados (vazio se o kill-switch estiver ativo)."""
    if user_models_disabled():
        return {}
    with _lock:
        return _load()[0]


def load_errors() -> tuple[LoadError, ...]:
    if user_models_disabled():
        return ()
    with _lock:
        return _load()[1]


def check(path: Path) -> str:
    """Roda o modelo com uma alimentação de exemplo, duas vezes. Levanta se falhar."""
    cls = load_file(path.resolve())
    grid = SizeGrid((1000.0, 500.0, 250.0, 125.0, 63.0))
    species = (Species("minerio", 4.5), Species("ganga", 2.7))
    feed = Stream(grid, species, np.tile([10.0, 5.0], (grid.n_classes, 1)), 60.0)
    inputs = dict.fromkeys(cls.inputs, feed)
    unit = cls(cls.Params())
    first, second = unit.calculate(inputs), unit.calculate(inputs)
    for port in cls.outputs:
        a, b = first[port], second[port]
        if (a.solids_tph != b.solids_tph).any() or a.water_tph != b.water_tph:
            raise ValueError("Respostas diferentes para a mesma entrada: o reciclo não converge")
    lines = [
        f"{port}: {s.solids_total_tph:.2f} t/h de sólidos, {s.water_tph:.2f} t/h de água"
        for port, s in first.items()
    ]
    return "\n".join([f"{cls.name} ({cls.type_id}): OK", *lines, *unit.warnings(inputs)])
