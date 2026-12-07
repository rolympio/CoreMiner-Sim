import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import third_party_licenses as licenses


def test_component_without_license_text_fails_the_build() -> None:
    with pytest.raises(SystemExit, match="sem-licenca"):
        licenses.render({"sem-licenca 1.0": []})


def test_python_components_cover_the_runtime_dependencies() -> None:
    names = " ".join(licenses.python_components())
    for expected in ("numpy", "scipy", "pydantic", "fastapi", "uvicorn", "pyinstaller", "Python"):
        assert expected in names
