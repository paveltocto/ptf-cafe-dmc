"""Pruebas de la fragmentación de rag/indexar.py (no necesitan chromadb)."""

from rag.indexar import IGNORADOS, fragmentar_markdown, fragmentar_python, recorrer

PY = '''"""Módulo."""
import os

X = 1


@app.get("/")
@otro
def raiz():
    return 1


class Pedido:
    pass
'''

MD = """Intro sin encabezado.

# Título
texto

## Uso
```bash
# esto no es un encabezado
```

#### nivel 4 no corta
### Detalle
fin
"""


def test_python_un_fragmento_por_funcion_o_clase_con_decoradores():
    frags = fragmentar_python("app/x.py", PY)
    assert [(f.nombre, f.inicio, f.fin) for f in frags] == [("raiz", 7, 10), ("Pedido", 13, 14)]
    assert frags[0].contenido.startswith('@app.get("/")')
    assert frags[0].id == "app/x.py:7"
    assert frags[0].texto.startswith("# app/x.py · raiz\n")
    assert frags[0].metadatos == {
        "ruta": "app/x.py", "nombre": "raiz", "tipo": "python", "inicio": 7, "fin": 10
    }


def test_python_sin_definiciones_se_indexa_completo():
    frags = fragmentar_python("scripts/s.py", "import os\nprint(os.name)\n")
    assert [(f.nombre, f.inicio, f.fin) for f in frags] == [("s.py", 1, 2)]


def test_markdown_un_fragmento_por_seccion():
    frags = fragmentar_markdown("docs/a.md", MD)
    assert [(f.nombre, f.inicio, f.fin) for f in frags] == [
        ("a.md", 1, 2),
        ("Título", 3, 5),
        ("Uso", 6, 11),
        ("Detalle", 12, 13),
    ]
    assert all(f.tipo == "markdown" for f in frags)


def test_recorrer_ignora_directorios(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    for d in IGNORADOS:
        (tmp_path / d).mkdir()
        (tmp_path / d / "b.py").write_text("x = 1\n")
    assert [p.name for p in recorrer(tmp_path)] == ["a.py"]
