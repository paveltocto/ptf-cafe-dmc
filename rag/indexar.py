"""Indexa el código y la documentación del repo en Chroma.

Uso: poetry run python rag/indexar.py   (requiere `poetry install --with rag`)

- .py: un fragmento por función o clase de primer nivel (con sus decoradores);
  si el archivo no tiene ninguna, se indexa completo.
- .md: un fragmento por sección (encabezados #, ## y ###).

Reindexado completo: borra la colección "codigo" y la vuelve a crear.
"""

from __future__ import annotations

import ast
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_CHROMA = RAIZ / ".chroma"
COLECCION = "codigo"
IGNORADOS = {".venv", ".git", ".chroma", "logs", "__pycache__", ".pytest_cache", ".ruff_cache"}
TAMANO_LOTE = 100

ENCABEZADO_MD = re.compile(r"^(#{1,3})\s+(.+?)\s*#*\s*$")
VALLA_MD = re.compile(r"^\s*(```|~~~)")


@dataclass(frozen=True)
class Fragmento:
    ruta: str
    nombre: str
    tipo: str
    inicio: int
    fin: int
    contenido: str

    @property
    def id(self) -> str:
        return f"{self.ruta}:{self.inicio}"

    @property
    def texto(self) -> str:
        return f"# {self.ruta} · {self.nombre}\n{self.contenido}"

    @property
    def metadatos(self) -> dict:
        return {
            "ruta": self.ruta,
            "nombre": self.nombre,
            "tipo": self.tipo,
            "inicio": self.inicio,
            "fin": self.fin,
        }


def recorrer(raiz: Path = RAIZ):
    """Devuelve los .py y .md de la raíz, saltando los directorios ignorados."""
    for actual, dirs, archivos in os.walk(raiz):
        dirs[:] = sorted(d for d in dirs if d not in IGNORADOS)
        for nombre in sorted(archivos):
            if nombre.endswith((".py", ".md")):
                yield Path(actual) / nombre


def fragmentar_python(ruta: str, texto: str) -> list[Fragmento]:
    lineas = texto.splitlines()
    if not lineas:
        return []
    try:
        arbol = ast.parse(texto)
    except SyntaxError as exc:
        print(f"⚠️  {ruta}: no se pudo analizar ({exc.msg}); se indexa completo", file=sys.stderr)
        arbol = None

    fragmentos = []
    tipos = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    for nodo in arbol.body if arbol else []:
        if not isinstance(nodo, tipos):
            continue
        inicio = min([nodo.lineno, *(d.lineno for d in nodo.decorator_list)])
        fin = nodo.end_lineno or nodo.lineno
        fragmentos.append(
            Fragmento(ruta, nodo.name, "python", inicio, fin, "\n".join(lineas[inicio - 1 : fin]))
        )
    if not fragmentos:
        fragmentos.append(Fragmento(ruta, Path(ruta).name, "python", 1, len(lineas), texto))
    return fragmentos


def fragmentar_markdown(ruta: str, texto: str) -> list[Fragmento]:
    lineas = texto.splitlines()
    # (línea de inicio, nombre) de cada sección; los encabezados dentro de bloques de código no cuentan.
    secciones: list[tuple[int, str]] = []
    en_codigo = False
    for n, linea in enumerate(lineas, start=1):
        if VALLA_MD.match(linea):
            en_codigo = not en_codigo
            continue
        if not en_codigo and (m := ENCABEZADO_MD.match(linea)):
            secciones.append((n, m.group(2)))

    # Texto anterior al primer encabezado: se indexa con el nombre del archivo.
    primera = secciones[0][0] if secciones else len(lineas) + 1
    if any(linea.strip() for linea in lineas[: primera - 1]):
        secciones.insert(0, (1, Path(ruta).name))

    fragmentos = []
    for i, (inicio, nombre) in enumerate(secciones):
        fin = secciones[i + 1][0] - 1 if i + 1 < len(secciones) else len(lineas)
        contenido = "\n".join(lineas[inicio - 1 : fin])
        fragmentos.append(Fragmento(ruta, nombre, "markdown", inicio, fin, contenido))
    return fragmentos


def fragmentar(archivo: Path, raiz: Path = RAIZ) -> list[Fragmento]:
    ruta = archivo.relative_to(raiz).as_posix()
    try:
        texto = archivo.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as exc:
        print(f"⚠️  {ruta}: no se pudo leer ({exc}); se omite", file=sys.stderr)
        return []
    if archivo.suffix == ".py":
        return fragmentar_python(ruta, texto)
    return fragmentar_markdown(ruta, texto)


def main() -> None:
    import chromadb

    fragmentos = [f for archivo in recorrer() for f in fragmentar(archivo)]

    cliente = chromadb.PersistentClient(path=str(DIR_CHROMA))
    if COLECCION in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(COLECCION)
    coleccion = cliente.create_collection(COLECCION, metadata={"hnsw:space": "cosine"})

    for i in range(0, len(fragmentos), TAMANO_LOTE):
        lote = fragmentos[i : i + TAMANO_LOTE]
        coleccion.add(
            ids=[f.id for f in lote],
            documents=[f.texto for f in lote],
            metadatas=[f.metadatos for f in lote],
        )

    print(
        f"✅ {len(fragmentos)} fragmentos indexados en .chroma/ (colección '{COLECCION}')",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
