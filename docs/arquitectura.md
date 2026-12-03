# Arquitectura de CaféDMC

Diagramas C4 de los dos primeros niveles. Las decisiones de stack están en
[ADR-0001](adr/0001-stack.md).

## 1. Contexto

Quién usa el sistema y para qué.

```mermaid
flowchart LR
    cliente["Cliente<br/>de la cafetería"]
    dev["Desarrollador"]
    agente["Agente IA"]
    sistema["CaféDMC<br/>sistema de pedidos"]

    cliente -->|"consulta carta<br/>y pide"| sistema
    dev -->|"desarrolla<br/>y prueba"| sistema
    dev -->|"delega tareas"| agente
    agente -->|"lee, prueba<br/>y modifica"| sistema
```

## 2. Contenedores

Piezas que se ejecutan y cómo se comunican.

```mermaid
flowchart LR
    cliente["Cliente"]
    agente["Agente IA"]

    subgraph cafedmc["CaféDMC"]
        ui["Pantalla<br/>Streamlit"]

        subgraph api["API FastAPI"]
            catalogo["Catálogo"]
            pedidos["Pedidos"]
        end

        mcp["Servidores<br/>MCP"]

        subgraph docker["Docker Compose"]
            db[("PostgreSQL 17")]
        end
    end

    cliente --> ui
    ui -->|"HTTP/JSON"| api
    catalogo -->|"SQL"| db
    pedidos -->|"SQL"| db

    agente --> mcp
    mcp -->|"SQL<br/>rol solo lectura"| db
    mcp -->|"HTTP<br/>escrituras"| api
```

- El agente nunca escribe directamente en la base de datos: lee con un rol de solo lectura
  y escribe a través de la API, que aplica las validaciones.
- Catálogo y pedidos son contextos de la misma API, no servicios separados.
