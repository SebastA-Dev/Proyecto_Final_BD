"""
Entidades de Dominio, Enums y Value Objects para Ventas, Pagos y Devoluciones.
Esquema de BD: ventas.
"""
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import List, Optional
import uuid


class EstadoPedido(str, Enum):
    PENDIENTE = "PENDIENTE"
    CONFIRMADO = "CONFIRMADO"
    DESPACHADO = "DESPACHADO"
    ENTREGADO = "ENTREGADO"
    CANCELADO = "CANCELADO"


class MedioPago(str, Enum):
    TRANSFERENCIA = "TRANSFERENCIA"
    TARJETA_CREDITO = "TARJETA_CREDITO"
    TARJETA_DEBITO = "TARJETA_DEBITO"
    EFECTIVO = "EFECTIVO"
    CHEQUE = "CHEQUE"
    CREDITO_DIRECTO = "CREDITO_DIRECTO"


class EstadoPago(str, Enum):
    PENDIENTE = "PENDIENTE"
    CONFIRMADO = "CONFIRMADO"
    RECHAZADO = "RECHAZADO"
    ANULADO = "ANULADO"


class TipoMotivo(str, Enum):
    DEFECTO_FABRICA = "DEFECTO_FABRICA"
    AVERIA_ENTREGA = "AVERIA_ENTREGA"
    ERROR_DESPACHO = "ERROR_DESPACHO"
    PRODUCTO_VENCIDO = "PRODUCTO_VENCIDO"
    DESISTIMIENTO_CLIENTE = "DESISTIMIENTO_CLIENTE"
    INCUMPLIMIENTO_ENTREGA = "INCUMPLIMIENTO_ENTREGA"


class EstadoDevolucion(str, Enum):
    SOLICITADA = "SOLICITADA"
    APROBADA = "APROBADA"
    RECHAZADA = "RECHAZADA"
    PROCESADA = "PROCESADA"


class CondicionProducto(str, Enum):
    APTO_REVENTA = "APTO_REVENTA"
    AVERIADO = "AVERIADO"
    DEFECTUOSO = "DEFECTUOSO"
    VENCIDO = "VENCIDO"


@dataclass
class DetallePedido:
    id_pedido: str
    id_sede: int
    id_producto: int
    cantidad: int
    precio_unitario: float

    def __post_init__(self):
        if self.id_sede not in (1, 2, 3, 4, 5):
            raise ValueError(f"id_sede fuera de rango (1-5): {self.id_sede}")
        if self.id_producto <= 0:
            raise ValueError("id_producto debe ser positivo.")
        if self.cantidad <= 0:
            raise ValueError(f"La cantidad debe ser positiva: {self.cantidad}")
        if self.precio_unitario <= 0:
            raise ValueError(f"El precio unitario debe ser positivo: {self.precio_unitario}")

    @property
    def subtotal(self) -> float:
        return round(self.cantidad * self.precio_unitario, 2)


@dataclass
class PedidoVenta:
    id_pedido: str
    id_sede: int
    id_relacion: str  # Saga Correlation UUID
    id_almacen: int
    id_cliente: int
    id_direccion_entrega: str  # UUID inmutable
    id_empleado: int
    total_registrado: float
    id_despacho: Optional[str] = None
    fecha_pedido: date = field(default_factory=date.today)
    estado: EstadoPedido = EstadoPedido.PENDIENTE
    rechazo: bool = False
    detalles: List[DetallePedido] = field(default_factory=list)

    def __post_init__(self):
        if not self.id_pedido:
            self.id_pedido = str(uuid.uuid4())
        if self.id_sede not in (1, 2, 3, 4, 5):
            raise ValueError(f"id_sede debe estar entre 1 y 5: {self.id_sede}")
        if not self.id_relacion:
            raise ValueError("El id_relacion (Saga ID) es obligatorio.")
        if self.id_almacen <= 0 or self.id_cliente <= 0 or self.id_empleado <= 0:
            raise ValueError("Los IDs de almacén, cliente y empleado deben ser positivos.")
        if not self.id_direccion_entrega:
            raise ValueError("id_direccion_entrega es obligatoria.")
        if self.total_registrado <= 0:
            raise ValueError(f"total_registrado debe ser mayor a 0: {self.total_registrado}")
        if not isinstance(self.estado, EstadoPedido):
            self.estado = EstadoPedido(self.estado)

    @property
    def total_calculado(self) -> float:
        return round(sum(d.subtotal for d in self.detalles), 2)

    def confirmar(self):
        if self.estado == EstadoPedido.CANCELADO:
            raise ValueError("No se puede confirmar un pedido cancelado.")
        self.estado = EstadoPedido.CONFIRMADO

    def despachar(self, id_despacho: str):
        if self.estado != EstadoPedido.CONFIRMADO:
            raise ValueError(f"Solo se puede despachar un pedido confirmado. Estado actual: {self.estado}")
        if not id_despacho:
            raise ValueError("id_despacho es obligatorio para despachar el pedido.")
        self.id_despacho = id_despacho
        self.estado = EstadoPedido.DESPACHADO

    def entregar(self):
        if self.estado != EstadoPedido.DESPACHADO:
            raise ValueError("Solo un pedido despachado puede marcarse como entregado.")
        self.estado = EstadoPedido.ENTREGADO

    def cancelar_con_rollback(self):
        """Compensación de Saga distribuida cuando falla un eslabón o el pago."""
        self.estado = EstadoPedido.CANCELADO
        self.rechazo = True


@dataclass
class Pago:
    id_pago: str
    id_pedido: str
    id_sede: int
    valor: float
    medio_pago: MedioPago
    estado: EstadoPago = EstadoPago.PENDIENTE
    fecha_pago: date = field(default_factory=date.today)
    rechazo: bool = False

    def __post_init__(self):
        if not self.id_pago:
            self.id_pago = str(uuid.uuid4())
        if self.id_sede not in (1, 2, 3, 4, 5):
            raise ValueError(f"id_sede debe ser entre 1 y 5: {self.id_sede}")
        if not self.id_pedido:
            raise ValueError("id_pedido es obligatorio.")
        if self.valor <= 0:
            raise ValueError(f"El valor del pago debe ser positivo: {self.valor}")
        if not isinstance(self.medio_pago, MedioPago):
            self.medio_pago = MedioPago(self.medio_pago)
        if not isinstance(self.estado, EstadoPago):
            self.estado = EstadoPago(self.estado)

    def confirmar(self):
        self.estado = EstadoPago.CONFIRMADO
        self.rechazo = False

    def rechazar(self):
        self.estado = EstadoPago.RECHAZADO
        self.rechazo = True


@dataclass
class MotivoDevolucion:
    id_motivo: int
    codigo_motivo: str
    tipo_motivo: TipoMotivo
    descripcion: str
    afecta_inventario_disponible: bool
    estado: str = "ACTIVO"

    def __post_init__(self):
        if not isinstance(self.tipo_motivo, TipoMotivo):
            self.tipo_motivo = TipoMotivo(self.tipo_motivo)


@dataclass
class DetalleDevolucion:
    id_devolucion: str
    id_producto: int
    cantidad: int
    condicion_producto: CondicionProducto

    def __post_init__(self):
        if self.id_producto <= 0:
            raise ValueError("id_producto debe ser positivo.")
        if self.cantidad <= 0:
            raise ValueError(f"cantidad devuelta debe ser positiva: {self.cantidad}")
        if not isinstance(self.condicion_producto, CondicionProducto):
            self.condicion_producto = CondicionProducto(self.condicion_producto)


@dataclass
class Devolucion:
    id_devolucion: str
    id_relacion: str  # Saga Correlation UUID
    id_pedido: str
    id_sede: int
    id_motivo: int
    fecha_solicitud: date = field(default_factory=date.today)
    estado: EstadoDevolucion = EstadoDevolucion.SOLICITADA
    rechazo: bool = False
    detalles: List[DetalleDevolucion] = field(default_factory=list)

    def __post_init__(self):
        if not self.id_devolucion:
            self.id_devolucion = str(uuid.uuid4())
        if not self.id_relacion:
            raise ValueError("id_relacion es obligatorio.")
        if not self.id_pedido:
            raise ValueError("id_pedido es obligatorio.")
        if self.id_sede not in (1, 2, 3, 4, 5):
            raise ValueError("id_sede debe ser entre 1 y 5.")
        if not isinstance(self.estado, EstadoDevolucion):
            self.estado = EstadoDevolucion(self.estado)

    def aprobar(self):
        self.estado = EstadoDevolucion.APROBADA

    def rechazar(self):
        self.estado = EstadoDevolucion.RECHAZADA
        self.rechazo = True

    def procesar(self):
        if self.estado != EstadoDevolucion.APROBADA:
            raise ValueError("Solo una devolución aprobada puede procesarse.")
        self.estado = EstadoDevolucion.PROCESADA
