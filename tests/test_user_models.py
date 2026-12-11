from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from coreminer.api import app
from coreminer.desktop import main
from coreminer.example import example_project
from coreminer.project import Project, simulate
from coreminer.solver.circuit import UnitError
from coreminer.user_models import check, load_errors, set_models_dir, user_models

EXAMPLE = Path(__file__).parents[1] / "examples" / "models" / "ciclone_neural.py"
GOOD = EXAMPLE.read_text(encoding="utf-8")


@pytest.fixture
def folder(tmp_path: Path) -> Iterator[Path]:
    set_models_dir(tmp_path)
    yield tmp_path
    set_models_dir(None)


def _project(sha: str = "") -> Project:
    project = example_project()
    cyclone = next(u for u in project.units if u.id == "ciclone")
    cyclone.type, cyclone.params = "usuario.meu", {"agua_underflow": 0.2}
    cyclone.model_sha256 = sha
    return project


def _write(folder: Path, text: str, name: str = "meu.py") -> None:
    (folder / name).write_text(text, encoding="utf-8")


def test_example_model_converges_in_closed_circuit(folder: Path) -> None:
    _write(folder, GOOD)
    result = simulate(_project(user_models()["usuario.meu"].sha256))
    assert result.global_residual_tph < 1e-5
    assert any("fora da faixa" in w for w in result.warnings)  # 53,8% e underflow rico
    assert not any("mudou" in w for w in result.warnings)
    assert not (folder / "__pycache__").exists()


def test_warns_when_the_file_changed(folder: Path) -> None:
    _write(folder, GOOD)
    assert any("mudou" in w for w in simulate(_project("0" * 64)).warnings)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('agua * p["agua_underflow"])', "0.0)", "balanço não fecha"),
        ("x = np.log10", 'x = feed["nada"]\n    np.log10', r"meu.py, linha \d+: KeyError"),
        ("(solidos - under,", "(solidos - under * 2,", "meu.py"),
        ('"overflow": (', '"outra": (', "saídas"),
    ],
)
def test_bad_results_name_the_unit(folder: Path, old: str, new: str, message: str) -> None:
    assert old in GOOD
    _write(folder, GOOD.replace(old, new))
    with pytest.raises(UnitError, match=message) as error:
        simulate(_project())
    assert error.value.unit == "ciclone"


def test_broken_files_are_listed_and_do_not_stop_the_app(folder: Path) -> None:
    _write(folder, "import sys\nsys.exit(1)\n", "sai.py")
    _write(folder, "SAIDAS = ['a']\n", "sem_funcao.py")
    _write(folder, GOOD.replace('"percentual_solidos"', '"percentual_solido"'), "erro.py")
    _write(folder, GOOD, "Com Espaco.py")
    _write(folder, GOOD, "_desligado.py")
    _write(folder, GOOD, "numpy.py")
    assert set(user_models()) == {"usuario.numpy"}
    assert {e.file for e in load_errors()} == {
        "Com Espaco.py",
        "erro.py",
        "sai.py",
        "sem_funcao.py",
    }
    client = TestClient(app, base_url="http://127.0.0.1")
    assert len(client.get("/api/user-models").json()["errors"]) == 4
    listed = {t["type"]: t for t in client.get("/api/equipment").json()}
    assert len(listed["usuario.numpy"]["sha256"]) == 64
    assert simulate(example_project()).global_residual_tph < 1e-5


def test_model_may_declare_dataclasses(folder: Path) -> None:
    extra = """from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Pesos:
    a: float = 1

"""
    _write(folder, extra + GOOD.split('"""', 2)[2])
    assert "usuario.meu" in user_models(), load_errors()


def test_check_command(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    main(["--testar-modelo", str(EXAMPLE)])
    assert "OK" in capsys.readouterr().out
    # Estado que muda a cada chamada impede o reciclo de convergir.
    changing = GOOD.replace(
        "fracao = p",
        "CHAMADAS.append(1)\n    rede = rede / len(CHAMADAS)\n    fracao = p",
    ).replace("B2 = -1.0", "B2 = -1.0\nCHAMADAS = []")
    _write(folder, changing)
    with pytest.raises(ValueError, match="diferentes"):
        check(folder / "meu.py")
    with pytest.raises(SystemExit, match="FALHOU"):
        main(["--testar-modelo", str(folder / "meu.py")])


def test_reload_endpoint_and_user_model_indicators(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from coreminer.user_models import init_models_dir_from_env

    with_ind = (
        GOOD
        + "\n\ndef indicadores(entradas, p):\n"
        + '    return {"Carga (t/h)": float(entradas["feed"]["solidos"].sum())}\n'
    )
    _write(folder, with_ind, "meu.py")
    result = simulate(_project())
    assert result.unit_indicators["ciclone"]["Carga (t/h)"] > 100

    client = TestClient(app, base_url="http://127.0.0.1")
    assert "usuario.novo" not in {t["type"] for t in client.get("/api/equipment").json()}
    _write(folder, GOOD, "novo.py")
    reloaded = client.post("/api/user-models/reload")
    assert reloaded.status_code == 200
    assert "usuario.novo" in {t["type"] for t in client.get("/api/equipment").json()}

    set_models_dir(None)
    monkeypatch.setenv("COREMINER_MODELS_DIR", str(folder))
    init_models_dir_from_env()
    assert "usuario.novo" in user_models()
