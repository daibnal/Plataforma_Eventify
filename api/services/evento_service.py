from datetime import datetime

from api.database import db
from api.models.evento import Evento, EventoCambios

from api.utils.serializer import serializar_lista, serializar_documento

def listar_eventos():
    """
    Obtiene todos los eventos que no estan eliminados
    """
    return serializar_lista(db.eventos.find({"eliminado": {"$ne": True}}))

def listar_eliminados():
    """
    Obtiene los eventos eliminados logicamente (para poder restaurarlos)
    """
    return serializar_lista(db.eventos.find({"eliminado": True}))

def buscar_por_codigo(codigo: str):
    """
    Obtiene un evento no eliminado por su codigo
    """
    return serializar_documento(db.eventos.find_one({
        "codigo": codigo,
        "eliminado": {"$ne": True}
    }))

def filtrar_por_ciudad(ciudad: str):
    """
    Obtiene los eventos no eliminados de una ciudad
    """
    return serializar_lista(db.eventos.find({
        "ubicacion.ciudad": ciudad,
        "eliminado": {"$ne": True}
    }))

def agregar_evento(evento: Evento):
    """
        Agrega un nuevo evento
        params:
            evento: datos a agregar (incluye ubicacion y tickets embebidos)
        El codigo de un evento eliminado sigue reservado: no se puede reutilizar
    """
    if db.eventos.find_one({"codigo": evento.codigo}):
        return None

    db.eventos.insert_one(evento.model_dump())

    return {
        "mensaje": "Evento agregado correctamente"
    }

def actualizar_evento(codigo: str, cambios: EventoCambios):
    """
        Actualiza el titulo y la capacidad de un evento no eliminado
        Retorna cuantos eventos coincidieron con el codigo (0 = no existe)
    """
    resultado = db.eventos.update_one(
        {"codigo": codigo, "eliminado": {"$ne": True}},
        {"$set": {
            "titulo": cambios.titulo,
            "capacidad": cambios.capacidad
        }}
    )
    return resultado.matched_count

def eliminar_evento(codigo: str):
    """
        Elimina un evento de forma logica: no lo borra, lo marca como eliminado
        Retorna cuantos eventos se marcaron (0 = no existe o ya estaba eliminado)
    """
    resultado = db.eventos.update_one(
        {"codigo": codigo, "eliminado": {"$ne": True}},
        {"$set": {
            "eliminado": True,
            "fecha_eliminacion": datetime.now()
        }}
    )
    return resultado.matched_count

def restaurar_evento(codigo: str):
    """
        Restaura un evento eliminado logicamente
        Retorna cuantos eventos se restauraron (0 = no existe o no estaba eliminado)
    """
    resultado = db.eventos.update_one(
        {"codigo": codigo, "eliminado": True},
        {"$set": {
            "eliminado": False,
            "fecha_eliminacion": None
        }}
    )
    return resultado.matched_count