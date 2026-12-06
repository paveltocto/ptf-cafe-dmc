"""Genera la configuración MCP del proyecto para Claude Code, Antigravity, Gemini CLI y Codex.

Uso (desde la raíz del repo, con el Python del proyecto):
    poetry run python scripts/configurar_mcp.py

Solo se registran los servidores cuyo archivo exista. El comando es el Python que
ejecuta este script (sys.executable); con `poetry run` es el de .venv.
Los archivos generados contienen rutas absolutas de esta máquina (están en .gitignore).
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

SERVIDORES = {
    "cafe-archivos": "mcp_servers/fs_server.py",
    "cafe-db": "mcp_servers/db_server.py",
    "cafe-contexto": "mcp_servers/rag_server.py",
}


def servidores_existentes() -> dict[str, dict]:
    """nombre -> {command, args} para los servidores cuyo archivo existe."""
    resultado = {}
    for nombre, relativa in SERVIDORES.items():
        archivo = RAIZ / relativa
        if archivo.is_file():
            resultado[nombre] = {"command": sys.executable, "args": [str(archivo)]}
    return resultado


def _escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8", newline="\n")


def _json(ruta: Path, datos: dict) -> None:
    _escribir(ruta, json.dumps(datos, indent=2, ensure_ascii=False) + "\n")


def _toml_texto(valor: str) -> str:
    # json.dumps produce una cadena TOML válida (escapa \ y "), también en Windows.
    return json.dumps(valor, ensure_ascii=False)


def _toml_codex(servidores: dict[str, dict]) -> str:
    bloques = []
    for nombre, cfg in servidores.items():
        args = ", ".join(_toml_texto(a) for a in cfg["args"])
        bloques.append(
            f"[mcp_servers.{_toml_texto(nombre)}]\n"
            f"command = {_toml_texto(cfg['command'])}\n"
            f"args = [{args}]\n"
            f"startup_timeout_sec = 30\n"
        )
    return "\n".join(bloques)


def main() -> None:
    servidores = servidores_existentes()
    if not servidores:
        sys.exit("No existe ningún servidor MCP en mcp_servers/.")

    archivos = {
        ".mcp.json": lambda r: _json(r, {"mcpServers": servidores}),
        ".agents/mcp_config.json": lambda r: _json(r, {"mcpServers": servidores}),
        ".gemini/settings.json": lambda r: _json(
            r, {"context": {"fileName": ["AGENTS.md"]}, "mcpServers": servidores}
        ),
        ".codex/config.toml": lambda r: _escribir(r, _toml_codex(servidores)),
    }
    for relativa, escribir in archivos.items():
        escribir(RAIZ / relativa)

    print(f"✅ Configuración escrita para: {', '.join(servidores)}")
    for relativa in archivos:
        print(f"  - {relativa}")
    print(f"Python usado: {sys.executable}")


if __name__ == "__main__":
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    main()
