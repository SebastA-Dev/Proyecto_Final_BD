"""
Entidades de Dominio y Enums para Gestión de Terceros (Clientes y Proveedores).
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import re
from typing import List, Optional
import uuid

class EstadoGeneral(str, Enum):
    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"

class NombreSegmento(str, Enum):
    MINORISTA = "MINORISTA"
    MAYORISTA = "MAYORISTA"
    CORPORATIVO = "CORPORATIVO"
    DISTRIBUIDOR = "DISTRIBUIDOR"

class TipoDocumento(str, Enum):
    CC = "CC"
    NIT = "NIT"
    CE = "CE"
    PASAPORTE = "PASAPORTE"
    TAX_ID = "TAX_ID"

class AmbitoCliente(str, Enum):
    NACIONAL = "NACIONAL"
    INTERNACIONAL = "INTERNACIONAL"

class Incoterm(str, Enum):
    EXW = "EXW"
    FOB = "FOB"
    CIF = "CIF"
    DAP = "DAP"
    DDP = "DDP"


@dataclass
class Proveedor:
    id_proveedor: Optional[int]
    identificacion: str
    razon_social: str
    id_pais: int  # REF catalogo.paises
    ciudad: str
    correo: str
    telefono: str
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if not self.identificacion or not self.identificacion.strip():
            raise ValueError("La identificación del proveedor es obligatoria.")
        if not self.razon_social or not self.razon_social.strip():
            raise ValueError("La razón social es obligatoria.")
        if self.id_pais <= 0:
            raise ValueError("El id_pais debe ser positivo.")
        if not self.correo or "@" not in self.correo:
            raise ValueError("El correo del proveedor no tiene un formato válido.")

    def esta_activo(self) -> bool:
        return self.estado == EstadoGeneral.ACTIVO


@dataclass
class ProductoProveedor:
    id_producto: int  # REF catalogo.productos
    id_proveedor: int
    costo_referencia: float
    plazo_entrega_dias: int
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if self.id_producto <= 0:
            raise ValueError("El id_producto debe ser positivo.")
        if self.id_proveedor <= 0:
            raise ValueError("El id_proveedor debe ser positivo.")
        if self.costo_referencia <= 0:
            raise ValueError(f"El costo de referencia debe ser positivo: {self.costo_referencia}")
        if self.plazo_entrega_dias <= 0:
            raise ValueError(f"El plazo de entrega en días debe ser positivo: {self.plazo_entrega_dias}")


@dataclass
class SegmentoCliente:
    id_segmento: Optional[int]
    nombre_segmento: NombreSegmento
    porcentaje_descuento_base: float
    dias_plazo_maximo: int
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if not isinstance(self.nombre_segmento, NombreSegmento):
            self.nombre_segmento = NombreSegmento(self.nombre_segmento)
        if not (0.0 <= self.porcentaje_descuento_base <= 100.0):
            raise ValueError(f"El porcentaje de descuento debe estar entre 0 y 100: {self.porcentaje_descuento_base}")
        if self.dias_plazo_maximo < 0:
            raise ValueError(f"Los días de plazo no pueden ser negativos: {self.dias_plazo_maximo}")


@dataclass
class ClienteInternacional:
    id_cliente: Optional[int]
    id_pais_residencia: int  # REF catalogo.paises
    codigo_tax_id: str
    incoterm_habitual: Incoterm
    exento_impuestos: bool = True

    def __post_init__(self):
        if not self.codigo_tax_id or not self.codigo_tax_id.strip():
            raise ValueError("El código TAX_ID es obligatorio para clientes internacionales.")
        if not isinstance(self.incoterm_habitual, Incoterm):
            self.incoterm_habitual = Incoterm(self.incoterm_habitual)


@dataclass
class DireccionCliente:
    """Entidad de historial inmutable append-only con UUIDv7."""
    id_direccion: str
    id_cliente: int
    ciudad: str
    direccion_entrega: str
    nombre_sucursal: str
    es_principal: bool = False
    fecha_registro: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if not self.id_direccion:
            self.id_direccion = str(uuid.uuid4())
        if self.id_cliente <= 0:
            raise ValueError("El id_cliente debe ser positivo.")
        if not self.direccion_entrega or not self.direccion_entrega.strip():
            raise ValueError("La dirección de entrega es obligatoria.")
        if not self.nombre_sucursal or not self.nombre_sucursal.strip():
            raise ValueError("El nombre de sucursal es obligatorio.")


@dataclass
class Cliente:
    id_cliente: Optional[int]
    id_segmento: int
    tipo_documento: TipoDocumento
    num_documento: str
    nombre_completo: str
    correo: str
    telefono: str
    ambito_cliente: AmbitoCliente
    cupo_credito: float = 0.0
    estado: EstadoGeneral = EstadoGeneral.ACTIVO
    datos_internacionales: Optional[ClienteInternacional] = None
    direcciones: List[DireccionCliente] = field(default_factory=list)

    def __post_init__(self):
        if not isinstance(self.tipo_documento, TipoDocumento):
            self.tipo_documento = TipoDocumento(self.tipo_documento)
        if not isinstance(self.ambito_cliente, AmbitoCliente):
            self.ambito_cliente = AmbitoCliente(self.ambito_cliente)
        if not self.num_documento or not self.num_documento.strip():
            raise ValueError("El número de documento es obligatorio.")
        if not self.nombre_completo or not self.nombre_completo.strip():
            raise ValueError("El nombre completo es obligatorio.")
        if not self.correo or "@" not in self.correo:
            raise ValueError("El correo electrónico no es válido.")
        if self.cupo_credito < 0:
            raise ValueError(f"El cupo de crédito no puede ser negativo: {self.cupo_credito}")
        if self.ambito_cliente == AmbitoCliente.INTERNACIONAL and self.datos_internacionales is None:
            raise ValueError("Un cliente INTERNACIONAL debe contar con sus datos aduaneros internacionales.")

    def tiene_cupo_disponible(self, monto_solicitado: float, saldo_actual_deuda: float = 0.0) -> bool:
        disponible = self.cupo_credito - saldo_actual_deuda
        return disponible >= monto_solicitado
