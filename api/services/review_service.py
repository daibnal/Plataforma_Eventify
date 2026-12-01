from datetime import datetime, timezone
from api.database import db
from api.models.review_evaluacion import ReviewEvaluacion

from api.utils.serializer import serializar_lista

def _a_datetime_utc(valor) -> datetime | None:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.replace(tzinfo=timezone.utc) if valor.tzinfo is None else valor.astimezone(timezone.utc)
    if isinstance(valor, str):
        dt = datetime.fromisoformat(valor.replace("Z", "+00:00"))
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    return None

def listar_reviews():
    """
    Obtiene todas las reseñas
    """
    return serializar_lista(db.review_evaluaciones.find())

def agregar_review(review: ReviewEvaluacion):
    """
    Agrega una nueva reseña validando:
    - Usuario y evento activo/no eliminado existentes
    - Evento ya finalizado (fecha_hora_fin <= ahora)
    - Compra previa del usuario para ese evento
    - Que no exista una reseña previa del mismo usuario para ese evento
    """
    usuario = db.usuarios.find_one({"run": review.run, "dv": review.dv})
    evento = db.eventos.find_one({
        "codigo": review.codigo_evento,
        "eliminado": {"$ne": True},
    })

    if not usuario or not evento:
        return {"error": "not_found", "detalle": "Usuario o evento no encontrado (o evento eliminado)."}

    fecha_fin = _a_datetime_utc(evento.get("fecha_hora_fin"))
    if fecha_fin and fecha_fin > datetime.now(timezone.utc):
        return {
            "error": "bad_request",
            "detalle": "Solo se pueden reseñar eventos que ya hayan finalizado.",
        }

    compra = db.ordenes_compra.find_one({
        "usuario_id": usuario["_id"],
        "evento_id": evento["_id"],
    })
    if not compra:
        return {
            "error": "bad_request",
            "detalle": "El usuario debe tener una orden de compra registrada en este evento para reseñarlo.",
        }

    duplicada = db.review_evaluaciones.find_one({
        "usuario_id": usuario["_id"],
        "evento_id": evento["_id"],
    })
    if duplicada:
        return {
            "error": "bad_request",
            "detalle": "Este usuario ya registró una reseña para este evento.",
        }

    documento = {
        "usuario_id": usuario["_id"],
        "evento_id": evento["_id"],
        "calificacion": review.calificacion,
        "comentario": review.comentario,
    }

    db.review_evaluaciones.insert_one(documento)

    return {
        "mensaje": "Reseña agregada correctamente"
    }