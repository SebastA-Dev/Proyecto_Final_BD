"""
Entidades de Dominio y Enums para Inventarios y Transferencias.
"""
from dataclasses import dataclass, field
from datetime import datetime, date, timezone
from enum import Enum
from typing import List, Optional
import uuid

class EstadoTransferencia(str, Enum):
    SOLICITADA = "SOLICITADA"
    EN_TRANSITO = "EN_TRANSITO"
    RECIBIDA = "RECIBIDA"
    RECIBIDA_CON_DIFERENCIA = "RECIBIDA_CON_DIFERENCIA"
    CANCELADA = "CANCELADA"

class TipoAjuste(str, Enum):
    MERMA_AVERIA = "MERMA_AVERIA"
    BAJA_VENCIMIENTO = "BAJA_VENCIMIENTO"
    PERDIDA_ROBO = "PERDIDA_ROBO"
    SOBRANTE_CONTEO = "SOBRANTE_CONTEO"
    FALTANTE_CONTEO = "FALTANTE_CONTEO"

class EstadoAjuste(str, Enum):
    APLICADO = "APLICADO"
    ANULADO = "ANULADO"


@dataclass
class ItemInventario:
    """Entidad de inventario físico y reserva en almacén particionado por id_sede."""
    id_sede: int
    id_almacen: int
    id_producto: int
    id_ubicacion: int
    existencia_fisica: int = 0
    existencia_reservada: int = 0
    stock_minimo: int = 0
    fecha_actualizacion: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self):
        if self.id_sede <= 0 or self.id_almacen <= 0 or self.id_producto <= 0:
            raise ValueError("Los IDs de sede, almacén y producto deben ser positivos.")
        if self.existencia_fisica < 0:
            raise ValueError(f"La existencia física no puede ser negativa: {self.existencia_fisica}")
        if self.existencia_reservada < 0:
            raise ValueError(f"La existencia reservada no puede ser negativa: {self.existencia_reservada}")
        if self.existencia_reservada > self.existencia_fisica:
            raise ValueError(
                f"La existencia reservada ({self.existencia_reservada}) supera la existencia física ({self.existencia_fisica})."
            )
        if self.stock_minimo < 0:
            raise ValueError(f"El stock mínimo no puede ser negativo: {self.stock_minimo}")

    @property
    def existencia_disponible(self) -> int:
        return self.existencia_fisica - self.existencia_reservada

    def reservar(self, cantidad: int) -> None:
        if cantidad <= 0:
            raise ValueError(f"La cantidad a reservar debe ser positiva: {cantidad}")
        if cantidad > self.existencia_disponible:
            raise ValueError(
                f"Stock insuficiente. Solicitado: {cantidad}, Disponible: {self.existencia_disponible} "
                f"(Físico: {self.existencia_fisica}, Reservado: {self.existencia_reservada})"
            )
        self.existencia_reservada += cantidad
        self.fecha_actualizacion = datetime.now(timezone.utc)

    def liberar_reserva(self, cantidad: int) -> None:
        if cantidad <= 0:
            raise ValueError(f"La cantidad a liberar debe ser positiva: {cantidad}")
        if cantidad > self.existencia_reservada:
            raise ValueError(f"No se puede liberar más reserva ({cantidad}) que la reservada actual ({self.existencia_reservada})")
        self.existencia_reservada -= cantidad
        self.fecha_actualizacion = datetime.now(timezone.utc)

    def confirmar_despacho_reserva(self, cantidad: int) -> None:
        """Descuenta tanto la reserva como el stock físico al realizar la entrega física."""
        if cantidad <= 0:
            raise ValueError(f"La cantidad a despachar debe ser positiva: {cantidad}")
        if cantidad > self.existencia_reservada:
            raise ValueError(f"La cantidad a despachar ({cantidad}) supera la reserva ({self.existencia_reservada})")
        self.existencia_fisica -= cantidad
        self.existencia_reservada -= cantidad
        self.fecha_actualizacion = datetime.now(timezone.utc)

    def ingresar_stock_fisico(self, cantidad: int) -> None:
        """Ingreso por compra, devolución o ajuste positivo."""
        if cantidad <= 0:
            raise ValueError(f"La cantidad a ingresar debe ser positiva: {cantidad}")
        self.existencia_fisica += cantidad
        self.fecha_actualizacion = datetime.now(timezone.utc)


@dataclass
class DetalleTransferencia:
    id_transferencia: str
    id_producto: int
    cantidad_enviada: int
    cantidad_recibida: int = 0

    def __post_init__(self):
        if self.id_producto <= 0:
            raise ValueError("El id_producto debe ser positivo.")
        if self.cantidad_enviada <= 0:
            raise ValueError(f"La cantidad enviada debe ser positiva: {self.cantidad_enviada}")
        if self.cantidad_recibida < 0:
            raise ValueError(f"La cantidad recibida no puede ser negativa: {self.cantidad_recibida}")


@dataclass
class Transferencia:
    id_transferencia: str
    id_relacion: str  # Saga Correlation UUID
    id_almacen_origen: int
    id_almacen_destino: int
    id_despacho: str  # REF transporte
    fecha_solicitud: date = field(default_factory=date.today)
    fecha_despacho: Optional[date] = None
    fecha_recepcion: Optional[date] = None
    estado: EstadoTransferencia = EstadoTransferencia.SOLICITADA
    rechazo: bool = False
    items: List[DetalleTransferencia] = field(default_factory=list)

    def __post_init__(self):
        if not self.id_transferencia:
            self.id_transferencia = str(uuid.uuid4())
        if not self.id_relacion:
            raise ValueError("El id_relacion es obligatorio.")
        if self.id_almacen_origen == self.id_almacen_destino:
            raise ValueError("El almacén de origen y destino no pueden ser el mismo.")
        if not isinstance(self.estado, EstadoTransferencia):
            self.estado = EstadoTransferencia(self.estado)

    def marcar_despachada(self, fecha: Optional[date] = None):
        self.estado = EstadoTransferencia.EN_TRANSITO
        self.fecha_despacho = fecha or date.today()

    def marcar_recibida(self, tiene_diferencias: bool = False, fecha: Optional[date] = None):
        self.estado = EstadoTransferencia.RECIBIDA_CON_DIFERENCIA if tiene_diferencias else EstadoTransferencia.RECIBIDA
        self.fecha_recepcion = fecha or date.today()

    def cancelar_con_rollback(self):
        self.estado = EstadoTransferencia.CANCELADA
        self.rechazo = True


@dataclass
class AjusteInventario:
    id_ajuste: str
    id_sede: int
    id_almacen: int
    id_producto: int
    id_empleado_autoriza: int
    tipo_ajuste: TipoAjuste
    cantidad_ajustada: int
    justificacion: str
    fecha_ajuste: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    estado: EstadoAjuste = EstadoAjuste.APLICADO
    rechazo: bool = False

    def __post_init__(self):
        if not self.id_ajuste:
            self.id_ajuste = str(uuid.uuid4())
        if self.cantidad_ajustada <= 0:
            raise ValueError(f"La cantidad ajustada debe ser positiva: {self.cantidad_ajustada}")
        if not self.justificacion or not self.justificacion.strip():
            raise ValueError("La justificación del ajuste es obligatoria.")
        if not isinstance(self.tipo_ajuste, TipoAjuste):
            self.tipo_ajuste = TipoAjuste(self.tipo_ajuste)
        if not isinstance(self.estado, EstadoAjuste):
            self.estado = EstadoAjuste(self.estado)
