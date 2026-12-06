"""Busca en el índice de Chroma creado por rag/indexar.py.

Uso: poetry run python rag/buscar.py "¿dónde se crean los pedidos?"
     (requiere `poetry install --with rag` y haber ejecutado rag/indexar.py)
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_CHROMA = RAIZ / ".chroma"
COLECCION = "codigo"
SIN_INDICE = "No hay índice. Ejecuta: poetry run python rag/indexar.py"
CAMPOS = ("ruta", "nombre", "tipo", "inicio", "fin")


def _coleccion():
    import chromadb
    from chromadb.errors import NotFoundError

    # Sin este chequeo, PersistentClient crearía un .chroma/ vacío.
    if not DIR_CHROMA.is_dir():
        raise RuntimeError(SIN_INDICE)
    cliente = chromadb.PersistentClient(path=str(DIR_CHROMA))
    try:
        return cliente.get_collection(COLECCION)
    except NotFoundError as exc:
        raise RuntimeError(SIN_INDICE) from exc


def buscar(consulta: str, n: int = 3) -> list[dict]:
    """Devuelve los n fragmentos más cercanos a la consulta, del más al menos parecido."""
    res = _coleccion().query(query_texts=[consulta], n_results=n)
    return [
        {
            **{campo: meta[campo] for campo in CAMPOS},
            "distancia": round(distancia, 3),
            "fragmento": documento,
        }
        for meta, distancia, documento in zip(
            res["metadatas"][0], res["distances"][0], res["documents"][0], strict=True
        )
    ]


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit('Uso: poetry run python rag/buscar.py "tu pregunta"')
    try:
        resultados = buscar(" ".join(sys.argv[1:]))
    except RuntimeError as exc:
        sys.exit(str(exc))
    for r in resultados:
        print(f"{r['distancia']:.3f}  {r['ruta']}:{r['inicio']}-{r['fin']}  ({r['nombre']})")


if __name__ == "__main__":
    main()
