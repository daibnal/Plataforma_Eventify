from pydantic import BaseModel

class OrdenCompra(BaseModel):
    run: str
    dv: str
    codigo_evento: str
    tipo_ticket: str
    cantidad: int