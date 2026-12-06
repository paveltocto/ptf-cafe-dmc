"""Pruebas de la API contra PostgreSQL (base cafe_test, ver conftest.py)."""


def test_salud(cliente):
    assert cliente.get("/salud").json() == {"estado": "ok"}


def test_listar_productos(cliente):
    r = cliente.get("/productos")
    assert r.status_code == 200
    assert len(r.json()) == 8


def test_filtrar_por_categoria(cliente):
    r = cliente.get("/productos", params={"categoria": "Pastelería"})
    assert {p["nombre"] for p in r.json()} == {"Croissant", "Torta de chocolate"}


def test_producto_inexistente(cliente):
    assert cliente.get("/productos/999").status_code == 404


def test_disponible_con_poco_stock(cliente):
    # La torta (id 8) es el producto con menos stock: 20 unidades
    r = cliente.get("/productos/8/disponible", params={"cantidad": 20})
    assert r.status_code == 200
    assert r.json() == {"disponible": True, "stock": 20}
    r = cliente.get("/productos/8/disponible", params={"cantidad": 21})
    assert r.json() == {"disponible": False, "stock": 20}


def test_disponible_producto_inexistente(cliente):
    assert cliente.get("/productos/999/disponible", params={"cantidad": 1}).status_code == 404


def test_disponible_cantidad_invalida(cliente):
    assert cliente.get("/productos/8/disponible", params={"cantidad": 0}).status_code == 422
    assert cliente.get("/productos/8/disponible").status_code == 422


def test_crear_pedido_calcula_total(cliente):
    r = cliente.post("/pedidos", json={"cliente_id": 1, "items": [
        {"producto_id": 1, "cantidad": 2}, {"producto_id": 7, "cantidad": 1}]})
    assert r.status_code == 201
    assert r.json()["total"] == 20.5  # 2 x 7.00 + 1 x 6.50


def test_stock_insuficiente(cliente):
    # La torta (id 8) tiene 20 unidades: el primer pedido de 15 pasa, el segundo no
    pedido = {"cliente_id": 1, "items": [{"producto_id": 8, "cantidad": 15}]}
    assert cliente.post("/pedidos", json=pedido).status_code == 201
    assert cliente.post("/pedidos", json=pedido).status_code == 409


def test_lineas_repetidas_no_superan_stock(cliente):
    # Dos líneas de 15 tortas en el MISMO pedido suman 30 > 20: 409 y no se descuenta nada
    r = cliente.post("/pedidos", json={"cliente_id": 1, "items": [
        {"producto_id": 8, "cantidad": 15}, {"producto_id": 8, "cantidad": 15}]})
    assert r.status_code == 409
    assert cliente.get("/productos/8").json()["stock"] == 20


def test_cantidad_maxima(cliente):
    r = cliente.post("/pedidos", json={"cliente_id": 1, "items": [{"producto_id": 1, "cantidad": 21}]})
    assert r.status_code == 422