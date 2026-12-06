"""Cliente MCP de prueba (sin agente) para servidores MCP del proyecto.

Uso:
    python scripts/probar_mcp.py <servidor> [herramienta] [clave=valor ...]

<servidor> puede ser una URL (empieza con "http") o la ruta a un archivo .py,
que se lanza como proceso hijo por stdio con el mismo Python que ejecuta este script.

Ejemplos:
    poetry run python scripts/probar_mcp.py mcp_servers/fs_server.py
    poetry run python scripts/probar_mcp.py mcp_servers/fs_server.py leer_archivo ruta=AGENTS.md
    poetry run python scripts/probar_mcp.py http://127.0.0.1:8765/mcp listar_archivos carpeta=app
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters


def _valor(texto: str):
    """Interpreta el valor como JSON (números, true, listas...) y si no, como texto."""
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        return texto


def _argumentos(pares: list[str]) -> dict:
    resultado = {}
    for par in pares:
        clave, separador, valor = par.partition("=")
        if not separador or not clave:
            sys.exit(f"Argumento inválido '{par}': usa clave=valor")
        resultado[clave] = _valor(valor)
    return resultado


def _destino(servidor: str):
    if servidor.startswith("http"):
        return servidor
    archivo = Path(servidor).resolve()
    if not archivo.is_file():
        sys.exit(f"No existe el archivo de servidor: {servidor}")
    return StdioServerParameters(command=sys.executable, args=[str(archivo)])


async def main(servidor: str, herramienta: str | None, argumentos: dict) -> None:
    async with Client(_destino(servidor)) as cliente:
        listado = await cliente.list_tools()
        print("Herramientas:", [t.name for t in listado.tools])
        if herramienta is None:
            return
        resultado = await cliente.call_tool(herramienta, argumentos)
        print("¿Error?:", bool(resultado.is_error))
        for bloque in resultado.content:
            print(getattr(bloque, "text", bloque))


if __name__ == "__main__":
    # Consola de Windows: evita UnicodeEncodeError con tildes y símbolos.
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, _argumentos(sys.argv[3:])))
