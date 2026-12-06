# ☕ CaféDMC

Sistema de pedidos para una cafetería. Tiene una API en FastAPI, una pantalla en Streamlit
y una base PostgreSQL 17 que corre en Docker. Las migraciones del esquema se hacen con Alembic.

## Requisitos

- Python 3.11 o superior
- [Poetry](https://python-poetry.org/) 2.x
- Docker Desktop (o Docker Engine con Compose)

## Puesta en marcha

```bash
# 1. Instalar las dependencias
poetry install

# 2. Levantar PostgreSQL (escucha en localhost:5433)
docker compose up -d

# 3. Crear el esquema con las migraciones
poetry run alembic upgrade head

# 4. Cargar los datos de prueba (añade --reset para vaciar las tablas y recargarlas)
poetry run python -m scripts.sembrar_datos

# 5. Levantar la API en http://127.0.0.1:8000 (documentación en /docs)
poetry run uvicorn app.main:app --reload

# 6. En otra terminal, levantar la pantalla
poetry run streamlit run ui/streamlit_app.py
```

### Variables de entorno

| Variable      | Uso                              | Valor por defecto                            |
|---------------|----------------------------------|----------------------------------------------|
| `CAFE_DB_URL` | Conexión de la API y de Alembic  | `postgresql://cafe:cafe@localhost:5433/cafe` |
| `CAFE_API`    | URL de la API que usa Streamlit  | `http://127.0.0.1:8000`                      |

> Las credenciales de `docker-compose.yml` son solo para desarrollo local.

## API

| Método | Ruta                       | Descripción                                                 |
|--------|----------------------------|-------------------------------------------------------------|
| GET    | `/salud`                   | Comprueba que la API responde                               |
| GET    | `/productos?categoria=...` | Lista los productos activos, con filtro opcional por categoría |
| GET    | `/productos/{id}`          | Devuelve un producto (404 si no existe)                     |
| GET    | `/productos/{id}/disponible?cantidad=N` | Indica si hay stock para N unidades: `{"disponible", "stock"}` |
| POST   | `/pedidos`                 | Crea un pedido: valida el stock, lo descuenta y calcula el total |
| GET    | `/pedidos/{id}`            | Devuelve un pedido (404 si no existe)                       |

Ejemplo de pedido:

```bash
curl -X POST http://127.0.0.1:8000/pedidos \
  -H "Content-Type: application/json" \
  -d '{"cliente_id": 1, "items": [{"producto_id": 3, "cantidad": 2}]}'
```

Respuestas de `POST /pedidos`: **201** si se crea el pedido, **404** si el cliente o un
producto no existe, **409** si no hay stock suficiente y **422** si los datos no son válidos
(cada línea admite una cantidad de 1 a 20). El pedido se crea en una transacción: si
cualquier línea falla, no se guarda nada.

## Estructura

```
app/            API FastAPI (monolito modular)
  main.py         punto de entrada y /salud
  catalogo.py     contexto catálogo: productos y categorías
  pedidos.py      contexto pedidos: clientes, pedidos y detalle
  modelos.py      contratos Pydantic
  db.py           conexión a PostgreSQL (psycopg)
ui/             pantalla Streamlit (solo habla con la API)
alembic/        migraciones del esquema
scripts/        scripts de apoyo (carga de datos de prueba)
tests/          pruebas con pytest
docs/           arquitectura (C4), ADR y bitácora
```

## Pruebas y estilo

```bash
poetry run pytest -q
poetry run ruff check .
```

Las pruebas necesitan que PostgreSQL esté levantado. En cada ejecución crean una base
aparte, `cafe_test`, le aplican las migraciones y vuelven a cargar los datos antes de cada
prueba. La base `cafe` no se toca.

## Reglas del proyecto

- Las dependencias se añaden con `poetry add` (o `poetry add --group dev`); no se editan a mano.
- El SQL siempre va parametrizado.
- Cada endpoint tiene al menos una prueba.
- Cada cambio de esquema es una migración nueva de Alembic (`poetry run alembic revision -m "..."`).

Los agentes de IA tienen sus instrucciones en [AGENTS.md](AGENTS.md).

## Documentación

- [Arquitectura (diagramas C4)](docs/arquitectura.md)
- [ADR-0001: stack tecnológico](docs/adr/0001-stack.md)
- [Bitácora de sesiones](docs/bitacora.md)
