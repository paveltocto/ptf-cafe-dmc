# ADR-0001: Stack tecnológico de CaféDMC

- **Estado:** Propuesto
- **Fecha:** 2026-12-03

## Contexto

- El equipo sabe Python.
- Cada alumno ejecuta el sistema en su laptop con Docker Desktop.
- La API, el agente y los servidores MCP acceden a la base de datos a la vez.
- El esquema tiene que evolucionar sin perder datos.
- El agente necesita un usuario de base de datos de solo lectura.
- Los agentes de IA tienen que poder leer, probar y modificar el sistema.

## Decisión

- **Lenguaje:** Python 3.11+.
- **Dependencias y entorno:** Poetry.
- **API:** FastAPI + Pydantic.
- **Base de datos:** PostgreSQL 17 en Docker Compose, con migraciones Alembic.
- **Pantalla:** Streamlit.
- **Calidad:** pytest para las pruebas y ruff para el estilo.

## Consecuencias

**Positivas (+)**

- Un solo lenguaje, que el equipo ya conoce, para la API, la pantalla, el agente y las pruebas.
- PostgreSQL admite muchas conexiones a la vez y tiene roles con permisos (`GRANT SELECT`), lo que permite crear el usuario de solo lectura del agente.
- Docker Compose da a cada alumno la misma base con un solo comando.
- Alembic versiona el esquema: cada cambio es una migración que se revisa y se puede deshacer, sin perder datos.
- Los tipos de Pydantic, el OpenAPI que genera FastAPI y los comandos estándar (`poetry run pytest`, `ruff`) ayudan a los agentes de IA a entender y verificar sus cambios.

**Negativas (−)**

- Hace falta Docker Desktop, que consume recursos en la laptop.
- Hay más piezas que montar a mano que en un framework "todo incluido": ORM o SQL, migraciones y autenticación.
- Streamlit sirve para pantallas internas, no para una interfaz pública a medida.
- Alembic añade un paso de disciplina: nunca se cambia el esquema a mano.

## Alternativas consideradas

- **Django (+ DRF):** trae ORM, migraciones y panel de administración. Se descarta porque es más pesado y tiene más convenciones implícitas que FastAPI. Además, sus tipos no están en las firmas, lo que hace más difícil que un agente de IA lea y valide el código. Tampoco aprovecharíamos su capa de plantillas, porque la pantalla es Streamlit.
- **SQLite:** no requiere servidor y es trivial de instalar. Se descarta porque solo admite un escritor a la vez (choca con el acceso simultáneo de la API, el agente y los servidores MCP) y no tiene usuarios ni roles, así que no permite un usuario de solo lectura. Además, sus `ALTER TABLE` son limitados, lo que complica las migraciones.
- **Flask:** es más simple, pero no valida datos ni genera documentación OpenAPI de serie. FastAPI con Pydantic da ambas cosas.
