# AGENTS.md — CaféDMC

## 1. Qué es el sistema

Sistema de pedidos de una cafetería: API en FastAPI, pantalla en Streamlit y base PostgreSQL 17
en Docker (contenedor `cafe-db`, puerto 5433 de tu máquina). Migraciones con Alembic.
Proyecto gestionado con Poetry (package-mode = false).

## 2. Comandos

Puesta en marcha desde un clon limpio, en este orden y desde la raíz del repo:

1. Variables de entorno: `cp .env.example .env` (la migración del rol `cafe_lector` lee
   `CAFE_LECTOR_PASSWORD` de ahí).
2. Levantar PostgreSQL: `docker compose up -d` (espera a que `docker compose ps` muestre
   `healthy`). Si otro proyecto ya usa el nombre `cafe-db` o el puerto 5433, páralo antes.
3. Instalar dependencias: `poetry install` (con el RAG, grupo opcional `rag` con chromadb:
   `poetry install --with rag`). Desactiva antes cualquier virtualenv activo (`deactivate`):
   si no, Poetry instala en él en lugar de crear `.venv` en el proyecto.
4. Aplicar las migraciones: `poetry run alembic upgrade head`
5. Cargar los datos de prueba: `poetry run python -m scripts.sembrar_datos`
   (añade `--reset` para vaciar las tablas y recargarlas).

Otros comandos:

- Pruebas: `poetry run pytest -q` (necesitan PostgreSQL levantado; crean y usan una base
  aparte, `cafe_test`, y no tocan `cafe`).
- Estilo: `poetry run ruff check .`
- API en `http://127.0.0.1:8000`: `poetry run uvicorn app.main:app --reload`
- Pantalla: `poetry run streamlit run ui/streamlit_app.py`
- Parar la base: `docker compose down` (conserva los datos); `docker compose down -v` los borra.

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
- MCP: usamos el SDK oficial `mcp` serie 2.x (`"mcp[cli]>=2.3,<3"`). Importa el servidor con
  `from mcp.server import MCPServer`. No uses `mcp.server.fastmcp` ni `FastMCP`: son de la 1.x.
- Antes de terminar un cambio, `poetry run pytest -q` y `poetry run ruff check .` deben pasar.

## 5. Herramientas MCP

- `cafe-archivos` (`mcp_servers/fs_server.py`): servidor de solo lectura con dos herramientas,
  `listar_archivos` y `leer_archivo`, limitadas a la raíz del proyecto. Bloquea `.env`, `.git`,
  `.venv`, `.chroma`, `logs` y `__pycache__`, y no lee archivos de más de 100 000 bytes.
- `cafe-db` (`mcp_servers/db_server.py`): solo ejecuta consultas `SELECT` con el rol
  `cafe_lector` (máximo 50 filas y 5 s por consulta). El esquema está en el recurso
  `esquema://cafe`. `crear_pedido` no escribe en la base: pasa por la API, así que requiere
  la API levantada con uvicorn. Todas las llamadas quedan en `logs/auditoria.jsonl`.
- Los permisos de la base van en migraciones. Cada tabla nueva necesita un
  `GRANT SELECT` explícito a `cafe_lector`; sin él, `cafe-db` no puede leerla.
- `cafe-contexto` (`mcp_servers/rag_server.py`): `buscar_codigo` busca por significado en el
  código y la documentación. Úsalo ANTES de modificar algo que no sabes dónde está.
- Reindexar tras cambios en código o docs: `poetry run python rag/indexar.py`.
- Probarlo sin agente: `poetry run python scripts/probar_mcp.py mcp_servers/fs_server.py`
  (añade `leer_archivo ruta=AGENTS.md` para llamar a una herramienta).
- Regenerar la configuración MCP (Claude Code, Antigravity, Gemini CLI y Codex):
  `poetry run python scripts/configurar_mcp.py`.
