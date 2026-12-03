# AGENTS.md — CaféDMC

## 1. Qué es el sistema

Sistema de pedidos de una cafetería: API en FastAPI y pantalla en Streamlit.
La base PostgreSQL en Docker llega en la sesión 2. Proyecto gestionado con Poetry (package-mode = false).

## 2. Comandos (Poetry)

- Instalar dependencias: `poetry install`
- Pruebas: `poetry run pytest -q`
- Estilo: `poetry run ruff check .`

Todavía no hay comandos para levantar la API, la pantalla o la base de datos.
No los inventes: se añadirán aquí cuando existan.

## 3. Arquitectura

- `app/`: código de la aplicación (API FastAPI y pantalla Streamlit).
- `tests/`: pruebas con pytest. pytest usa la raíz del repo como `pythonpath`.
- `scripts/`: scripts de apoyo para desarrollo y operación.
- `docs/adr/`: registros de decisiones de arquitectura (ADR), numerados `NNNN-titulo.md`.

## 4. Reglas

- Las dependencias se añaden solo con `poetry add` (`poetry add --group dev` para las de
  desarrollo). Nunca edites a mano las dependencias de `pyproject.toml` ni `poetry.lock`.
- El SQL siempre va parametrizado. Nunca concatenes ni interpoles valores en las consultas.
- Cada endpoint tiene al menos una prueba en `tests/`.
- Cada cambio de esquema de la base de datos es una migración. Nunca alteres el esquema a mano.
- No leas, muestres ni modifiques `.env` ni otros archivos de secretos.
- Antes de terminar un cambio, `poetry run pytest -q` y `poetry run ruff check .` deben pasar.
