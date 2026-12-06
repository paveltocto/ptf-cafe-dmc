"""Servidor MCP "cafe-contexto": búsqueda semántica en el código del proyecto.

Reutiliza rag/buscar.py, así que necesita `poetry install --with rag` y haber
ejecutado `poetry run python rag/indexar.py`.

IMPORTANTE: stdout es el canal del protocolo MCP (stdio). Nunca uses print();
todo el logging va a stderr.
"""

import logging
import sys
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from rag.buscar import buscar  # necesita RAIZ en sys.path (línea anterior)

logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("cafe-contexto")

CANTIDAD_MINIMA = 1
CANTIDAD_MAXIMA = 8

mcp = MCPServer("cafe-contexto")


@mcp.tool()
def buscar_codigo(consulta: str, cantidad: int = 4) -> list[dict]:
    """Busca por significado en el código y la documentación del proyecto CaféDMC.

    Args:
        consulta: Pregunta o descripción en lenguaje natural, por ejemplo
            "¿dónde se crean los pedidos?".
        cantidad: Número de fragmentos a devolver (entre 1 y 8; por defecto 4).

    Devuelve los fragmentos más parecidos primero, cada uno con su ruta, sus
    líneas (inicio y fin) y el fragmento de texto.
    """
    cantidad = max(CANTIDAD_MINIMA, min(cantidad, CANTIDAD_MAXIMA))
    log.info("buscar_codigo(%r, cantidad=%d)", consulta, cantidad)
    try:
        return buscar(consulta, n=cantidad)
    except RuntimeError as exc:
        raise ToolError(str(exc)) from exc


if __name__ == "__main__":
    log.info("cafe-contexto por stdio (raíz: %s)", RAIZ)
    mcp.run()
