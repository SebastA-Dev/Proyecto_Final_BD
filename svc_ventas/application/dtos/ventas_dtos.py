"""
DTOs para la capa de aplicación de Ventas.
"""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class DetallePedidoInputDTO:
    id_producto: int
    cantidad: int
    precio_unitario: float


@dataclass
class CrearPedidoDTO:
    id_sede: int
    id_relacion: str
    id_almacen: int
    id_cliente: int
    id_direccion_entrega: str
    id_empleado: int
    items: List[DetallePedidoInputDTO] = field(default_factory=list)


@dataclass
class RegistrarPagoDTO:
    id_pedido: str
    id_sede: int
    valor: float
    medio_pago: str


@dataclass
class DetalleDevolucionInputDTO:
    id_producto: int
    cantidad: int
    condicion_producto: str


@dataclass
class RegistrarDevolucionDTO:
    id_relacion: str
    id_pedido: str
    id_sede: int
    id_motivo: int
    items: List[DetalleDevolucionInputDTO] = field(default_factory=list)
