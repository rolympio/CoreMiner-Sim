# -*- mode: python -*-
# Uso: npm run build --prefix web && uv run pyinstaller coreminer.spec
import shutil
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules, copy_metadata

try:  # extra opcional "opc" (servidor OPC UA da Planta Virtual)
    ASYNCUA = [*collect_submodules("asyncua")]
except Exception:  # noqa: BLE001
    ASYNCUA = []

a = Analysis(
    ["scripts/desktop_entry.py"],
    datas=[("web/dist", "web"), *copy_metadata("coreminer")],  # metadados: entry points e versão
    hiddenimports=[
        *collect_submodules("coreminer"),
        *collect_submodules("uvicorn"),
        *ASYNCUA,
        "defusedxml",
    ],
    excludes=["tkinter", "pytest", "mypy"],
)
pyz = PYZ(a.pure)
# Aplicativo de janela (sem console) e, ao lado, a versão de terminal para `--testar-modelo`.
exe = EXE(pyz, a.scripts, exclude_binaries=True, name="CoreMinerSim", console=False,
          icon="installer/coreminer.ico")
exe_console = EXE(pyz, a.scripts, exclude_binaries=True, name="CoreMinerSim-console", console=True,
                  icon="installer/coreminer.ico")
COLLECT(exe, exe_console, a.binaries, a.datas, name="CoreMinerSim")

# Pasta dos modelos do usuário, com o exemplo desativado (nomes com _ são ignorados).
models = Path(DISTPATH) / "CoreMinerSim" / "modelos"
models.mkdir(exist_ok=True)
shutil.copy("examples/models/ciclone_neural.py", models / "_ciclone_neural.py")
shutil.copy("docs/modelos_proprios.md", models / "LEIA-ME.md")
