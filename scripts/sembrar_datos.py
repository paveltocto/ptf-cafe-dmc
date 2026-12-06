"""Carga datos de prueba. El esquema NO se crea aquí: lo crean las migraciones.

Uso:  poetry run python -m scripts.sembrar_datos          (solo si la base está vacía)
      poetry run python -m scripts.sembrar_datos --reset  (vacía las tablas y recarga)
"""
import sys

import psycopg

from app.db import url_db

TABLAS = ["categorias", "productos", "clientes", "pedidos", "detalle_pedido"]
CATEGORIAS = ["Café", "Bebidas frías", "Pastelería"]
PRODUCTOS = [  # (nombre, categoría, precio, stock)
    ("Espresso", "Café", 7.0, 100),
    ("Americano", "Café", 8.0, 100),
    ("Capuchino", "Café", 10.5, 80),
    ("Latte", "Café", 11.0, 80),
    ("Frappé de vainilla", "Bebidas frías", 14.0, 40),
    ("Limonada", "Bebidas frías", 9.0, 60),
    ("Croissant", "Pastelería", 6.5, 30),
    ("Torta de chocolate", "Pastelería", 12.0, 20),
]
CLIENTES = [("Ana Torres", "ana@ejemplo.com"), ("Luis Ríos", "luis@ejemplo.com"),
            ("María Paz", "maria@ejemplo.com")]
PEDIDOS = [  # (email cliente, estado, [(producto, cantidad)])
    ("ana@ejemplo.com", "entregado", [("Capuchino", 2), ("Croissant", 2)]),
    ("luis@ejemplo.com", "pagado", [("Americano", 1), ("Torta de chocolate", 1)]),
    ("maria@ejemplo.com", "pendiente", [("Latte", 1)]),
    ("ana@ejemplo.com", "entregado", [("Espresso", 3)]),
]


def sembrar(url: str | None = None, reset: bool = False) -> bool:
    """Devuelve True si cargó datos, False si la base ya tenía datos."""
    with psycopg.connect(url or url_db()) as con:  # al salir sin error hace COMMIT
        if reset:
            # RESTART IDENTITY: los IDs vuelven a empezar en 1
            con.execute("TRUNCATE " + ", ".join(TABLAS) + " RESTART IDENTITY CASCADE")
        if con.execute("SELECT COUNT(*) FROM categorias").fetchone()[0] > 0:
            return False
        cur = con.cursor()
        cur.executemany("INSERT INTO categorias(nombre) VALUES (%s)", [(c,) for c in CATEGORIAS])
        cat = {n: i for i, n in cur.execute("SELECT id, nombre FROM categorias")}
        cur.executemany(
            "INSERT INTO productos(nombre, categoria_id, precio, stock) VALUES (%s, %s, %s, %s)",
            [(n, cat[c], p, s) for n, c, p, s in PRODUCTOS],
        )
        cur.executemany("INSERT INTO clientes(nombre, email) VALUES (%s, %s)", CLIENTES)
        prod = {n: (i, p) for i, n, p in cur.execute("SELECT id, nombre, precio FROM productos")}
        cli = {e: i for i, e in cur.execute("SELECT id, email FROM clientes")}
        for email, estado, items in PEDIDOS:
            total = sum(prod[n][1] * q for n, q in items)
            pid = cur.execute(
                "INSERT INTO pedidos(cliente_id, estado, total) VALUES (%s, %s, %s) RETURNING id",
                (cli[email], estado, total),
            ).fetchone()[0]
            cur.executemany(
                "INSERT INTO detalle_pedido(pedido_id, producto_id, cantidad, precio_unitario)"
                " VALUES (%s, %s, %s, %s)",
                [(pid, prod[n][0], q, prod[n][1]) for n, q in items],
            )
    return True


if __name__ == "__main__":
    if not sembrar(reset="--reset" in sys.argv):
        print("ℹ️  La base ya tenía datos; usa --reset para recargarla.")
    with psycopg.connect(url_db()) as con:
        for tabla in TABLAS:
            n = con.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]  # nombres fijos, no del usuario
            print(f"{tabla:<15} {n:>3} filas")
    print(f"✅ Datos listos en {url_db().rsplit('@', 1)[-1]}")