from fastapi import APIRouter, HTTPException
from api.models.orden_compra import OrdenCompra
from api.services.orden_service import listar_ordenes, agregar_orden

router = APIRouter(prefix="/ordenes", tags=["Órdenes de compra"])

@router.get("/")
def obtener_ordenes():
    return listar_ordenes()

@router.post("/", status_code=201)
def crear_orden(orden: OrdenCompra):
    if orden.cantidad < 1:
        raise HTTPException(status_code=400, detail="La cantidad debe ser al menos 1")

    resultado = agregar_orden(orden)
    if isinstance(resultado, dict) and "error" in resultado:
        status_code = 404 if resultado["error"] == "not_found" else 400
        raise HTTPException(
            status_code=status_code,
            detail=resultado.get("detalle", "Solicitud no válida"),
        )
    return resultado