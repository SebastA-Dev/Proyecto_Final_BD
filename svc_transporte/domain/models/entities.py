"""
Entidades de Dominio y Enums para Logística y Transporte.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import re
from typing import Optional
import uuid

class EstadoGeneral(str, Enum):
    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"

class TipoVehiculo(str, Enum):
    FURGON = "FURGON"
    CAMION_SENCILLO = "CAMION_SENCILLO"
    TRACTOCAMION = "TRACTOCAMION"
    REFRIGERADO = "REFRIGERADO"
    VAN = "VAN"

class EstadoVehiculo(str, Enum):
    ACTIVO = "ACTIVO"
    EN_MANTENIMIENTO = "EN_MANTENIMIENTO"
    INACTIVO = "INACTIVO"

class CategoriaLicencia(str, Enum):
    C1 = "C1"
    C2 = "C2"
    C3 = "C3"

class TipoOperacion(str, Enum):
    RECEPCION_COMPRA = "RECEPCION_COMPRA"
    TRANSFERENCIA_SEDE = "TRANSFERENCIA_SEDE"
    DESPACHO_VENTA = "DESPACHO_VENTA"

class ModalidadEnvio(str, Enum):
    TERRESTRE_URBANO = "TERRESTRE_URBANO"
    TERRESTRE_NACIONAL = "TERRESTRE_NACIONAL"
    AEREO = "AEREO"
    MARITIMO = "MARITIMO"

class EstadoEnvio(str, Enum):
    PROGRAMADO = "PROGRAMADO"
    EN_TRANSITO = "EN_TRANSITO"
    ENTREGADO = "ENTREGADO"
    INCIDENCIA = "INCIDENCIA"
    CANCELADO = "CANCELADO"


@dataclass
class EmpresaTransporte:
    id_transportadora: Optional[int]
    identificacion: str
    razon_social: str
    telefono: str
    correo: str
    es_flota_propia: bool = False
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if not self.identificacion or not self.identificacion.strip():
            raise ValueError("La identificación es obligatoria.")
        if not self.razon_social or not self.razon_social.strip():
            raise ValueError("La razón social es obligatoria.")
        if not self.correo or "@" not in self.correo:
            raise ValueError("El correo de la transportadora no es válido.")


@dataclass
class Vehiculo:
    id_vehiculo: Optional[int]
    id_transportadora: int
    placa: str
    tipo_vehiculo: TipoVehiculo
    capacidad_kg: float
    estado: EstadoVehiculo = EstadoVehiculo.ACTIVO

    def __post_init__(self):
        self.placa = self.placa.strip().upper()
        if not self.placa or len(self.placa) < 5:
            raise ValueError(f"Placa inválida: {self.placa}")
        if self.id_transportadora <= 0:
            raise ValueError("El id_transportadora debe ser positivo.")
        if self.capacidad_kg <= 0:
            raise ValueError(f"La capacidad en kg debe ser positiva: {self.capacidad_kg}")
        if not isinstance(self.tipo_vehiculo, TipoVehiculo):
            self.tipo_vehiculo = TipoVehiculo(self.tipo_vehiculo)
        if not isinstance(self.estado, EstadoVehiculo):
            self.estado = EstadoVehiculo(self.estado)

    def esta_disponible(self) -> bool:
        return self.estado == EstadoVehiculo.ACTIVO


@dataclass
class Conductor:
    id_conductor: Optional[int]
    id_transportadora: int
    num_documento: str
    nombre_completo: str
    categoria_licencia: CategoriaLicencia
    telefono: str
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if self.id_transportadora <= 0:
            raise ValueError("El id_transportadora debe ser positivo.")
        if not self.num_documento or not self.num_documento.strip():
            raise ValueError("El documento del conductor es obligatorio.")
        if not self.nombre_completo or not self.nombre_completo.strip():
            raise ValueError("El nombre del conductor es obligatorio.")
        if not isinstance(self.categoria_licencia, CategoriaLicencia):
            self.categoria_licencia = CategoriaLicencia(self.categoria_licencia)

    def esta_activo(self) -> bool:
        return self.estado == EstadoGeneral.ACTIVO


@dataclass
class DespachoTransporte:
    """Entidad transaccional con UUIDv7 y soporte Saga."""
    id_despacho: str
    id_relacion: str  # Saga Correlation UUID
    id_vehiculo: int
    id_conductor: int
    numero_guia: str
    tipo_operacion: TipoOperacion
    modalidad_envio: ModalidadEnvio
    fecha_salida: datetime
    fecha_entrega_real: Optional[datetime] = None
    costo_flete: float = 0.0
    estado_envio: EstadoEnvio = EstadoEnvio.PROGRAMADO
    rechazo: bool = False

    def __post_init__(self):
        if not self.id_despacho:
            self.id_despacho = str(uuid.uuid4())
        if not self.id_relacion:
            raise ValueError("El id_relacion (Saga Correlation ID) es obligatorio.")
        if not self.numero_guia or not self.numero_guia.strip():
            raise ValueError("El número de guía es obligatorio.")
        if self.costo_flete < 0:
            raise ValueError(f"El costo de flete no puede ser negativo: {self.costo_flete}")
        if not isinstance(self.tipo_operacion, TipoOperacion):
            self.tipo_operacion = TipoOperacion(self.tipo_operacion)
        if not isinstance(self.modalidad_envio, ModalidadEnvio):
            self.modalidad_envio = ModalidadEnvio(self.modalidad_envio)
        if not isinstance(self.estado_envio, EstadoEnvio):
            self.estado_envio = EstadoEnvio(self.estado_envio)

        if self.fecha_entrega_real and self.fecha_entrega_real < self.fecha_salida:
            raise ValueError("La fecha de entrega real no puede ser anterior a la fecha de salida.")

    def marcar_en_transito(self):
        if self.estado_envio != EstadoEnvio.PROGRAMADO:
            raise ValueError(f"No se puede pasar a EN_TRANSITO desde el estado {self.estado_envio.value}")
        self.estado_envio = EstadoEnvio.EN_TRANSITO

    def marcar_entregado(self, fecha_entrega: Optional[datetime] = None):
        if self.estado_envio not in [EstadoEnvio.PROGRAMADO, EstadoEnvio.EN_TRANSITO]:
            raise ValueError(f"No se puede entregar un despacho en estado {self.estado_envio.value}")
        self.estado_envio = EstadoEnvio.ENTREGADO
        self.fecha_entrega_real = fecha_entrega or datetime.now(timezone.utc)

    def cancelar_por_rechazo(self):
        """Compensación transaccional (Rollback Saga)."""
        self.estado_envio = EstadoEnvio.CANCELADO
        self.rechazo = True
