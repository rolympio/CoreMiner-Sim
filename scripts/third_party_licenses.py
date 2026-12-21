"""Reúne os avisos de licença do que vai dentro do pacote Windows.

Uso: uv run python scripts/third_party_licenses.py <pasta do pacote>
Falha se algum componente não trouxer texto de licença.
"""

import re
import shutil
import subprocess
import sys
from importlib.metadata import distribution
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_NAMES = re.compile(r"(licen[cs]e|copying|notice)", re.IGNORECASE)


# Publicados sem o arquivo; ambos MIT, do mesmo repositório do pacote indicado.
_SAME_LICENSE_AS = {"react-compiler-runtime": "react"}
# Sem texto de licença publicado: só a declaração dos metadados pode ser registrada (ver o arquivo).
_DECLARED_ONLY = {"proxy-tools": ROOT / "scripts" / "licenses" / "proxy-tools.txt"}


def _run(*command: str, cwd: Path = ROOT) -> str:
    executable = shutil.which(command[0])
    if executable is None:
        raise SystemExit(f"Comando não encontrado: {command[0]}")
    return subprocess.run(  # noqa: S603 - comandos fixos
        [executable, *command[1:]], cwd=cwd, check=True, capture_output=True, encoding="utf-8"
    ).stdout


def python_components() -> dict[str, list[Path]]:
    exported = _run("uv", "export", "--locked", "--no-dev", "--no-emit-project", "--no-hashes")
    names = re.findall(r"^([A-Za-z0-9_.-]+)==", exported, re.MULTILINE)
    components: dict[str, list[Path]] = {}
    # O carregador do PyInstaller vai dentro do .exe.
    for name in [*names, "pyinstaller"]:
        try:
            dist = distribution(name)
        except ModuleNotFoundError:  # dependência de outro sistema operacional
            continue
        found = [
            Path(str(dist.locate_file(f)))
            for f in dist.files or []
            if _NAMES.search(f.name) and f.suffix not in {".py", ".pyc"}
        ]
        components[f"{name} {dist.version}"] = found or (
            [_DECLARED_ONLY[name]] if name in _DECLARED_ONLY else []
        )
    python = Path(sys.base_prefix)
    components[f"Python {sys.version.split()[0]}"] = [
        p for p in (python / "LICENSE.txt", python / "LICENSE") if p.is_file()
    ]
    return components


def web_components() -> dict[str, list[Path]]:
    listed = _run("npm", "ls", "--omit=dev", "--all", "--parseable", cwd=ROOT / "web")
    folders = {Path(line) for line in listed.splitlines() if "node_modules" in line}
    components: dict[str, list[Path]] = {}
    for folder in sorted(folders):
        name = folder.relative_to(ROOT / "web").as_posix().split("node_modules/")[-1]
        if name in _SAME_LICENSE_AS:
            folder = ROOT / "web" / "node_modules" / _SAME_LICENSE_AS[name]
        components[f"npm: {name}"] = [
            p for p in folder.iterdir() if p.is_file() and _NAMES.search(p.name)
        ]
    return components


def render(components: dict[str, list[Path]]) -> str:
    missing = [name for name, files in components.items() if not files]
    if missing:
        raise SystemExit(f"Sem texto de licença: {', '.join(sorted(missing))}")
    return "\n".join(
        f"{'=' * 78}\n{name} — {path.name}\n{'=' * 78}\n"
        f"{path.read_text(encoding='utf-8', errors='replace').strip()}\n"
        for name, files in sorted(components.items())
        for path in sorted(files)
    )


def main() -> None:
    target = Path(sys.argv[1])
    text = render({**python_components(), **web_components()})
    (target / "THIRD_PARTY_LICENSES.txt").write_text(text, encoding="utf-8")
    shutil.copy(ROOT / "LICENSE", target / "LICENSE.txt")
    print(f"licenças gravadas: {len(text) // 1024} kB")


if __name__ == "__main__":
    main()
