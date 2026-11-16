"""
Entidades de Dominio y Enums para Compras y Abastecimiento.
"""
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import List, Optional
import uuid

class EstadoOrdenCompra(str, Enum):
    EMITIDA = "EMITIDA"
    RECIBIDA_PARCIAL = "RECIBIDA_PARCIAL"
    COMPLETADA = "COMPLETADA"
    CANCELADA = "CANCELADA"

class EstadoRecepcion(str, Enum):
    ACEPTADA_TOTAL = "ACEPTADA_TOTAL"
    ACEPTADA_PARCIAL = "ACEPTADA_PARCIAL"
    RECHAZADA = "RECHAZADA"


@dataclass
class DetalleOrdenCompra:
    id_orden_compra: str
    id_producto: int
    cantidad_solicitada: int
    costo_unitario: float

    def __post_init__(self):
        if self.id_producto <= 0:
            raise ValueError("El id_producto debe ser positivo.")
        if self.cantidad_solicitada <= 0:
            raise ValueError(f"La cantidad solicitada debe ser positiva: {self.cantidad_solicitada}")
        if self.costo_unitario <= 0:
            raise ValueError(f"El costo unitario debe ser positivo: {self.costo_unitario}")

    @property
    def subtotal(self) -> float:
        return round(self.cantidad_solicitada * self.costo_unitario, 2)


@dataclass
class OrdenCompra:
    id_orden_compra: str
    id_relacion: str  # Saga Correlation UUID
    id_proveedor: int
    id_almacen_destino: int
    id_empleado: int
    fecha_estimada: date
    fecha_orden: date = field(default_factory=date.today)
    estado: EstadoOrdenCompra = EstadoOrdenCompra.EMITIDA
    rechazo: bool = False
    detalles: List[DetalleOrdenCompra] = field(default_factory=list)

    def __post_init__(self):
        if not self.id_orden_compra:
            self.id_orden_compra = str(uuid.uuid4())
        if not self.id_relacion:
            raise ValueError("El id_relacion (Saga ID) es obligatorio.")
        if self.id_proveedor <= 0 or self.id_almacen_destino <= 0 or self.id_empleado <= 0:
            raise ValueError("Los IDs de proveedor, almacén y empleado deben ser positivos.")
        if self.fecha_estimada < self.fecha_orden:
            raise ValueError(f"La fecha estimada ({self.fecha_estimada}) no puede ser anterior a la de orden ({self.fecha_orden}).")
        if not isinstance(self.estado, EstadoOrdenCompra):
            self.estado = EstadoOrdenCompra(self.estado)

    @property
    def total_orden(self) -> float:
        return round(sum(d.subtotal for d in self.detalles), 2)

    def cancelar_con_rollback(self):
        self.estado = EstadoOrdenCompra.CANCELADA
        self.rechazo = True


@dataclass
class DetalleRecepcion:
    id_recepcion: str
    id_producto: int
    cantidad_recibida: int

    def __post_init__(self):
        if self.id_producto <= 0:
            raise ValueError("El id_producto debe ser positivo.")
        if self.cantidad_recibida <= 0:
            raise ValueError(f"La cantidad recibida debe ser positiva: {self.cantidad_recibida}")


@dataclass
class RecepcionCompra:
    id_recepcion: str
    id_relacion: str  # Saga Correlation UUID
    id_orden_compra: str
    id_despacho: str  # REF transporte.despachos_transporte
    fecha_recepcion: date = field(default_factory=date.today)
    estado: EstadoRecepcion = EstadoRecepcion.ACEPTADA_TOTAL
    rechazo: bool = False
    detalles: List[DetalleRecepcion] = field(default_factory=list)

    def __post_init__(self):
        if not self.id_recepcion:
            self.id_recepcion = str(uuid.uuid4())
        if not self.id_relacion:
            raise ValueError("El id_relacion es obligatorio.")
        if not self.id_orden_compra:
            raise ValueError("El id_orden_compra es obligatorio.")
        if not self.id_despacho:
            raise ValueError("El id_despacho es obligatorio.")
        if not isinstance(self.estado, EstadoRecepcion):
            self.estado = EstadoRecepcion(self.estado)

    def rechazar(self):
        self.estado = EstadoRecepcion.RECHAZADA
        self.rechazo = True
