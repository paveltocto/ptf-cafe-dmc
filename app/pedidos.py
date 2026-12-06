"""Contexto PEDIDOS: crea pedidos validando stock y calculando el total."""
from decimal import Decimal

from fastapi import APIRouter, HTTPException

from app.db import Conexion
from app.modelos import Pedido, PedidoNuevo

router = APIRouter(prefix="/pedidos", tags=["pedidos"])


@router.post("", response_model=Pedido, status_code=201)
def crear_pedido(datos: PedidoNuevo, con: Conexion):
    with con.transaction():  # todo o nada: si algo falla, se revierte
        if con.execute("SELECT 1 FROM clientes WHERE id = %s", (datos.cliente_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Cliente no encontrado")
        total = Decimal(0)
        lineas = []
        for item in datos.items:
            prod = con.execute(
                "SELECT id, precio, stock FROM productos WHERE id = %s AND activo"
                " FOR UPDATE",  # bloquea la fila: otro pedido espera a que terminemos
                (item.producto_id,),
            ).fetchone()
            if prod is None:
                raise HTTPException(status_code=404, detail=f"Producto {item.producto_id} no existe")
            if prod["stock"] < item.cantidad:
                raise HTTPException(status_code=409, detail=f"Stock insuficiente para producto {item.producto_id}")
            con.execute("UPDATE productos SET stock = stock - %s WHERE id = %s",
                        (item.cantidad, item.producto_id))
            total += prod["precio"] * item.cantidad
            lineas.append((item.producto_id, item.cantidad, prod["precio"]))
        pedido_id = con.execute(
            "INSERT INTO pedidos(cliente_id, total) VALUES (%s, %s) RETURNING id",
            (datos.cliente_id, total),
        ).fetchone()["id"]
        for producto_id, cantidad, precio in lineas:
            con.execute(
                "INSERT INTO detalle_pedido(pedido_id, producto_id, cantidad, precio_unitario)"
                " VALUES (%s, %s, %s, %s)", (pedido_id, producto_id, cantidad, precio))
    return {"id": pedido_id, "cliente_id": datos.cliente_id, "estado": "pendiente", "total": total}


@router.get("/{pedido_id}", response_model=Pedido)
def obtener_pedido(pedido_id: int, con: Conexion):
    fila = con.execute("SELECT id, cliente_id, estado, total FROM pedidos WHERE id = %s",
                       (pedido_id,)).fetchone()
    if fila is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return fila