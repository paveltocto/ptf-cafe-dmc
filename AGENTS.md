# AGENTS.md — CaféDMC

## 1. Qué es el sistema

Sistema de pedidos de una cafetería: API en FastAPI y pantalla en Streamlit.
La base PostgreSQL en Docker llega en la sesión 2. Proyecto gestionado con Poetry (package-mode = false).

## 2. Comandos (Poetry)

- Instalar dependencias: `poetry install`
- Instalar también el RAG (grupo opcional `rag`, con chromadb): `poetry install --with rag`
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
