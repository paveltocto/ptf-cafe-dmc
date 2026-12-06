"""Servidor MCP "cafe-archivos": lectura segura de archivos del proyecto.

IMPORTANTE: stdout es el canal del protocolo MCP (stdio). Nunca uses print();
todo el logging va a stderr.
"""

import logging
import os
import sys
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("cafe-archivos")

RAIZ = Path(os.environ.get("FS_RAIZ") or Path(__file__).resolve().parent.parent).resolve()
BLOQUEADOS = {".env", ".git", ".venv", ".chroma", "logs", "__pycache__"}
TAMANO_MAXIMO = 100_000  # bytes

mcp = MCPServer("cafe-archivos")


def _ruta_segura(relativa: str) -> Path:
    """Resuelve `relativa` dentro de RAIZ o lanza ToolError si no está permitida."""
    ruta = (RAIZ / relativa).resolve()  # resuelve ".." y enlaces simbólicos
    try:
        partes = ruta.relative_to(RAIZ).parts
    except ValueError:
        raise ToolError(f"Acceso denegado: '{relativa}' está fuera del proyecto") from None
    if any(parte in BLOQUEADOS for parte in partes):
        raise ToolError(f"Acceso denegado: '{relativa}' es una carpeta o archivo protegido")
    return ruta


@mcp.tool()
def listar_archivos(carpeta: str = ".") -> list[str]:
    """Lista el contenido de una carpeta del proyecto CaféDMC.

    Args:
        carpeta: Ruta relativa a la raíz del proyecto (por defecto "." = la raíz).

    Devuelve los nombres ordenados alfabéticamente; las carpetas terminan en "/".
    Se omiten carpetas y archivos protegidos (.env, .git, .venv, logs, etc.).
    """
    ruta = _ruta_segura(carpeta)
    if not ruta.exists():
        raise ToolError(f"La carpeta '{carpeta}' no existe")
    if not ruta.is_dir():
        raise ToolError(f"'{carpeta}' no es una carpeta")
    log.info("listar_archivos(%r)", carpeta)
    nombres = [
        hijo.name + "/" if hijo.is_dir() else hijo.name
        for hijo in ruta.iterdir()
        if hijo.name not in BLOQUEADOS
    ]
    return sorted(nombres)


@mcp.tool()
def leer_archivo(ruta: str) -> str:
    """Lee un archivo de texto UTF-8 del proyecto CaféDMC y devuelve su contenido.

    Args:
        ruta: Ruta relativa a la raíz del proyecto, por ejemplo "app/main.py".

    Falla si el archivo no existe, no es un archivo, supera 100 000 bytes,
    no es texto UTF-8 o está protegido (.env, .git, .venv, logs, etc.).
    """
    archivo = _ruta_segura(ruta)
    if not archivo.exists():
        raise ToolError(f"El archivo '{ruta}' no existe")
    if not archivo.is_file():
        raise ToolError(f"'{ruta}' no es un archivo")
    tamano = archivo.stat().st_size
    if tamano > TAMANO_MAXIMO:
        raise ToolError(
            f"El archivo '{ruta}' es demasiado grande ({tamano} bytes; máximo {TAMANO_MAXIMO})"
        )
    log.info("leer_archivo(%r)", ruta)
    try:
        return archivo.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ToolError(f"El archivo '{ruta}' no es texto UTF-8") from None


if __name__ == "__main__":
    if "--http" in sys.argv[1:]:
        log.info("cafe-archivos en streamable-http://127.0.0.1:8765/mcp (raíz: %s)", RAIZ)
        mcp.run("streamable-http", host="127.0.0.1", port=8765)
    else:
        log.info("cafe-archivos por stdio (raíz: %s)", RAIZ)
        mcp.run()
