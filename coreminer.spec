# -*- mode: python -*-
# Uso: npm run build --prefix web && uv run pyinstaller coreminer.spec
from PyInstaller.utils.hooks import collect_submodules, copy_metadata

a = Analysis(
    ["scripts/desktop_entry.py"],
    datas=[("web/dist", "web"), *copy_metadata("coreminer")],  # metadados: entry points e versão
    hiddenimports=[*collect_submodules("coreminer"), *collect_submodules("uvicorn")],
    excludes=["tkinter", "pytest", "mypy"],
)
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="CoreMinerSim", console=True)
COLLECT(exe, a.binaries, a.datas, name="CoreMinerSim")
