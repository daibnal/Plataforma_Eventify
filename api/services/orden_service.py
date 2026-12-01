from datetime import datetime

from api.database import db
from api.models.orden_compra import OrdenCompra

from api.utils.serializer import serializar_lista

def listar_ordenes():
    """
    Obtiene todas las ordenes de compra
    """
    return serializar_lista(db.ordenes_compra.find())

def agregar_orden(orden: OrdenCompra):
    """
        Agrega una nueva orden de compra y descuenta las entradas del evento
        1. Busca el usuario por RUN y el evento por codigo (no eliminado)
        2. Busca el tipo de ticket dentro del evento (embebido)
        3. Descuenta las entradas solo si hay stock suficiente
        4. Registra la orden con el total calculado (precio x cantidad)
    """
    usuario = db.usuarios.find_one({"run": orden.run, "dv": orden.dv})
    evento = db.eventos.find_one({"codigo": orden.codigo_evento, "eliminado": {"$ne": True}})

    if not usuario or not evento:
        return {"error": "not_found", "detalle": "Usuario o evento no encontrado (o evento eliminado)."}

    # Buscar el tipo de ticket dentro del arreglo embebido
    ticket = None
    for t in evento["tickets"]:
        if t["tipo"] == orden.tipo_ticket:
            ticket = t

    if not ticket:
        return {"error": "not_found", "detalle": f"El evento no tiene el ticket '{orden.tipo_ticket}'."}

    # Descontar entradas: solo si ESE ticket tiene stock suficiente
    resultado = db.eventos.update_one(
        {
            "_id": evento["_id"],
            "tickets": {
                "$elemMatch": {
                    "tipo": orden.tipo_ticket,
                    "disponibles": {"$gte": orden.cantidad}
                }
            }
        },
        {"$inc": {"tickets.$.disponibles": -orden.cantidad}}
    )

    if resultado.matched_count == 0:
        return {"error": "bad_request", "detalle": "No hay suficientes entradas disponibles para ese ticket."}

    total = ticket["precio"] * orden.cantidad

    documento = {
        "usuario_id": usuario["_id"],
        "evento_id": evento["_id"],
        "tipo_ticket": orden.tipo_ticket,
        "cantidad": orden.cantidad,
        "total": total,
        "fecha": datetime.now()
    }

    try:
        db.ordenes_compra.insert_one(documento)
    except Exception:
        # Si la orden no se pudo guardar, se devuelven las entradas
        db.eventos.update_one(
            {"_id": evento["_id"], "tickets.tipo": orden.tipo_ticket},
            {"$inc": {"tickets.$.disponibles": orden.cantidad}}
        )
        raise

    return {
        "mensaje": "Orden agregada correctamente",
        "total": total,
        "disponibles_restantes": ticket["disponibles"] - orden.cantidad
    }