"""
DTOs para Compras y Abastecimiento.
"""
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class DetalleOrdenInputDTO:
    id_producto: int
    cantidad_solicitada: int
    costo_unitario: float

@dataclass
class EmitirOrdenCompraDTO:
    id_relacion: str  # Saga Correlation
    id_proveedor: int
    id_almacen_destino: int
    id_empleado: int
    fecha_estimada: str  # YYYY-MM-DD
    items: List[DetalleOrdenInputDTO]

@dataclass
class DetalleRecepcionInputDTO:
    id_producto: int
    cantidad_recibida: int

@dataclass
class RegistrarRecepcionDTO:
    id_relacion: str
    id_orden_compra: str
    id_despacho: str
    estado: str  # ACEPTADA_TOTAL, ACEPTADA_PARCIAL, RECHAZADA
    items: List[DetalleRecepcionInputDTO]
