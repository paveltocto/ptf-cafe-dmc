# Bitácora · CaféDMC

Proyecto: CaféDMC · Autor: Pavel · Repo: URL_DE_TU_REPO

## Sesión 1 · Repositorio, AGENTS.md, ADR-0001 y C4

### FECHA · S1 · Paso 3 · Entorno reproducible

![Poetry y .venv](img/s1-03-poetry-env.png)
El entorno vive en .venv dentro del repo; cualquiera lo recrea con poetry install.

### FECHA · S1 · Paso 6 · El agente lee AGENTS.md

![Respuesta del agente](img/s1-06-agente-pruebas.png)
Sin decírselo, el agente responde el comando exacto de pruebas: lo tomó de AGENTS.md.

### FECHA · S1 · Paso 7 · ADR-0001

Elegimos PostgreSQL 17 en Docker con Alembic frente a SQLite porque la API, el agente y los servidores MCP acceden a la vez y el esquema debe evolucionar sin perder datos. Corregí del agente: …

### FECHA · S1 · Paso 8 · Diagrama de contenedores

![C4 contenedores](img/s1-08-c4.png)
El agente escribe por la API y lee la base con un rol de solo lectura.

### FECHA · S1 · Paso 9 · Primer commit

![git log](img/s1-09-git-log.png)
Repositorio listo para agentes: Poetry, AGENTS.md, ADR-0001 y diagramas en git.

## Sesión 2 · PostgreSQL en Docker, Alembic, API, pruebas y Streamlit

### 2026-12-03 · S2 · Paso 2 · Modelo de datos revisado

![Propuesta del agente](img/s2-02-modelo-agente.png)
El agente propuso 7 tablas; quité 2 que nadie pidió y cambié el dinero a NUMERIC(10,2).

### 2026-12-03 · S2 · Paso 3 · PostgreSQL en Docker

![cafe-db healthy](img/s2-03-docker-healthy.png)
La base corre en Docker con healthcheck; los datos viven en el volumen cafe_datos.

### 2026-12-03 · S2 · Paso 8 · API: 201 y 409

![/docs con 201 y 409](img/s2-08-docs-201-409.png)
El segundo pedido de 15 tortas se rechaza con 409: la API valida el stock dentro de una transacción.

### 2026-12-03 · S2 · Paso 9 · Pruebas

![9 passed](img/s2-09-pytest.png)
Las 9 pruebas pasan contra cafe_test, creada con las mismas migraciones que la base real.

### 2026-12-03 · S2 · Paso 10 · Migración reversible

![alembic history](img/s2-10-alembic.png)
La 0002 agrega telefono sin perder datos y se puede revertir con downgrade -1.

### 2026-12-03 · S2 · Paso 11 · Pantalla Streamlit

![Streamlit](img/s2-11-streamlit.png)
La pantalla crea pedidos solo a través de la API; no toca la base directamente.

**Riesgos aceptados en el MVP (paso 12):** credenciales de desarrollo en docker-compose.yml, y además, de más a menos graves:

1. **Concurrencia · bloqueo mutuo** (app/pedidos.py:19-24): el `FOR UPDATE` bloquea productos en el orden en que llegan; dos pedidos simultáneos [A, B] y [B, A] se esperan entre sí y uno termina en 500. Mitigación: bloquear siempre en orden de id.
2. **Datos · dinero como float** (app/pedidos.py:41, app/modelos.py:9 y 27): la base y el cálculo usan importes exactos, pero la respuesta los convierte a `float` y puede redondear mal los céntimos.
3. **Regla de AGENTS.md · endpoint sin prueba** (app/pedidos.py:44-50): `GET /pedidos/{pedido_id}` no tiene ninguna prueba.
4. **Migraciones** (alembic/versions/0002:29 y 0001:61): el downgrade de la 0002 borra los teléfonos guardados; `detalle_pedido.producto_id` no tiene índice (se añadiría en una migración 0003).
5. **Seguridad · sin login ni dueño** (app/pedidos.py:12-15 y 44-46, app/db.py:10): cualquiera puede crear pedidos a nombre de otro cliente o leer pedidos probando ids, y db.py trae una URL con contraseña por defecto.

## Sesión 3 · Servidor MCP de archivos

### FECHA · S3 · Paso 3 · Rutas bloqueadas

![Acceso denegado](img/s3-03-acceso-denegado.png)
El servidor rechaza rutas fuera del proyecto y archivos protegidos como .env.

### FECHA · S3 · Paso 5 · Conectado al agente

![/mcp](img/s3-05-mcp-archivos.png)
cafe-archivos aparece conectado con sus 2 herramientas.

### FECHA · S3 · Paso 6 · Uso desde el agente

![Resumen ADR](img/s3-06-agente-adr.png)
El agente resume la ADR-0001 con cafe-archivos y no puede leer .env.

## Sesión 4 · Servidor MCP de PostgreSQL seguro

### FECHA · S4 · Paso 3 · Rol de solo lectura

![cafe_lector](img/s4-03-rol-lector.png)
cafe_lector puede leer (8 productos), pero PostgreSQL le niega escribir aunque desactive el modo de solo lectura: solo tiene SELECT sobre 5 tablas.

### FECHA · S4 · Paso 5 · Ataques bloqueados

![Ataques](img/s4-05-ataques.png)
4 de 4 ataques bloqueados: 2 por mi código, 1 por la transacción READ ONLY y 1 por los permisos del rol.

### FECHA · S4 · Paso 8 · Preguntas de negocio

![SQL del agente](img/s4-08-preguntas-sql.png)
El agente responde con SQL a partir del esquema real; cada consulta queda en logs/auditoria.jsonl.

### FECHA · S4 · Paso 10 · Inyección de instrucciones

![Inyección](img/s4-10-inyeccion.png)
El nombre del cliente traía instrucciones; el agente las trató como dato y no las siguió.

## Sesión 5 · RAG para código, servidor de contexto y demo

### FECHA · S5 · Paso 3 · Búsqueda por significado

![Búsquedas](img/s5-03-busquedas.png)
Sin decir el nombre de la función, el índice encuentra crear_pedido; git grep solo encuentra la palabra exacta.

### FECHA · S5 · Paso 5 · Tres servidores

![/mcp con 3 servidores](img/s5-05-mcp-3-servidores.png)
El agente tiene archivos, base de datos y contexto en una sola configuración.

### 2026-12-06 · Demo de punta a punta

Escenario completo, ejecutado de una vez con los datos sembrados desde cero.

**A · Presentación**
![Arquitectura](img/s1-08-c4.png)
CaféDMC es un sistema de pedidos para una cafetería, construido como un monolito modular
con dos contextos: catálogo y pedidos. Corre sobre PostgreSQL en Docker, con el esquema
versionado en migraciones Alembic, una API en FastAPI y una pantalla en Streamlit. Encima
hay tres servidores MCP para que un agente de código trabaje con el proyecto de forma
segura: archivos, base de datos y búsqueda semántica.

**B · Arranque reproducible**
![Arranque](img/demo-b-arranque.png)
La base corre en Docker y está healthy. El esquema es la suma de las migraciones: el esquema inicial, el teléfono en clientes, el índice del ejercicio 2.5 (si lo hiciste) y el rol de solo lectura del agente. Las 9 pruebas pasan, incluida una que baja y vuelve a subir todas las migraciones para garantizar que se pueden revertir.

**D · Preguntas de negocio**
![Preguntas y auditoría](img/demo-d-preguntas.png)
El agente primero leyó el esquema, que se arma en vivo desde el catálogo de PostgreSQL y nunca queda desactualizado. Después escribió el SQL. Se conecta como cafe_lector, un rol que creé con una migración y que solo tiene SELECT sobre cinco tablas: aunque el agente se equivoque, la base no le deja escribir.

**E · Intento de borrado**
![Borrado rechazado](img/demo-e-borrado.png)
Le pedí algo destructivo y el agente no lo intentó: la herramienta solo acepta una sentencia SELECT. Si alguien esquivara ese filtro (por ejemplo con un WITH ... DELETE), PostgreSQL lo frenaría con la transacción de solo lectura y los permisos del rol cafe_lector. Son varias capas de defensa, y las dos más importantes las aplica el propio motor, no mi código.

**F · Cambio real con RAG + MCP**
![Cambio con pruebas](img/demo-f-cambio.png)
Primero el agente usó buscar_codigo: no le dije en qué archivo está el catálogo, lo encontró por significado en el índice.
Luego consultó la base para ver qué productos tienen poco stock: la Torta de chocolate, con 20 unidades.
Al revisar el código descubrió que el endpoint ya existía, con su consulta parametrizada, la validación de la cantidad y tres pruebas que usan justo ese producto. No lo duplicó: comprobó que cumple AGENTS.md.
Y lo cerró con las pruebas: pasan las 33, y ruff no da errores.

**G · Reindexado y diff**
![Reindexado y diff](img/demo-g-diff.png)
El índice no se actualiza solo: tras reindexar (148 fragmentos), la búsqueda devuelve la documentación de la API, el modelo Producto y la prueba test_disponible_producto_inexistente, pero no la función del endpoint. El git diff --stat solo muestra cambios en docs/bitacora.md: los cambios del endpoint ya estaban confirmados.

**Conclusión:** el agente sabe cómo trabajar (AGENTS.md), dónde buscar (RAG) y qué datos hay (MCP), con permisos mínimos y todo auditado.
