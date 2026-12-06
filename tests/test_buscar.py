"""Pruebas de rag/buscar.py (sin descargar el modelo de embeddings)."""

import pytest

pytest.importorskip("chromadb")

from rag import buscar as mod


class ColeccionFalsa:
    def query(self, query_texts, n_results):
        assert query_texts == ["pedidos"]
        assert n_results == 2
        meta = {"ruta": "app/api.py", "nombre": "crear", "tipo": "python", "inicio": 3, "fin": 9}
        return {
            "metadatas": [[meta, {**meta, "nombre": "listar", "inicio": 11, "fin": 15}]],
            "distances": [[0.123456, 0.4]],
            "documents": [["def crear(): ...", "def listar(): ..."]],
        }


def test_buscar_devuelve_metadatos_distancia_y_fragmento(monkeypatch):
    monkeypatch.setattr(mod, "_coleccion", ColeccionFalsa)
    res = mod.buscar("pedidos", n=2)
    assert res[0] == {
        "ruta": "app/api.py", "nombre": "crear", "tipo": "python", "inicio": 3, "fin": 9,
        "distancia": 0.123, "fragmento": "def crear(): ...",
    }
    assert [r["nombre"] for r in res] == ["crear", "listar"]


def test_sin_directorio_lanza_runtimeerror(monkeypatch, tmp_path):
    monkeypatch.setattr(mod, "DIR_CHROMA", tmp_path / "no_existe")
    with pytest.raises(RuntimeError, match="No hay índice"):
        mod.buscar("x")
    assert not (tmp_path / "no_existe").exists()


def test_sin_coleccion_lanza_runtimeerror(monkeypatch, tmp_path):
    monkeypatch.setattr(mod, "DIR_CHROMA", tmp_path)
    with pytest.raises(RuntimeError, match="Ejecuta: poetry run python rag/indexar.py"):
        mod.buscar("x")
