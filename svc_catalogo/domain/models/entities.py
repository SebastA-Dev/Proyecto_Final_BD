"""
Entidades de Dominio y Enums para Catálogo de Productos.
"""
from dataclasses import dataclass
from enum import Enum
import re
from typing import Optional

class EstadoGeneral(str, Enum):
    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"

class UnidadMedida(str, Enum):
    UNIDAD = "UNIDAD"
    CAJA = "CAJA"
    KG = "KG"
    LITRO = "LITRO"
    PALLET = "PALLET"

class OrigenComercial(str, Enum):
    NACIONAL = "NACIONAL"
    IMPORTADO = "IMPORTADO"

class EstadoProducto(str, Enum):
    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"
    DESCONTINUADO = "DESCONTINUADO"


@dataclass
class Pais:
    id_pais: Optional[int]
    codigo_iso: str  # 3 caracteres (ej. COL, USA, CHN)
    nombre: str
    moneda_oficial: str  # 3 caracteres (ej. COP, USD, CNY)
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        self.codigo_iso = self.codigo_iso.strip().upper()
        self.moneda_oficial = self.moneda_oficial.strip().upper()
        if len(self.codigo_iso) != 3:
            raise ValueError(f"El código ISO debe tener exactamente 3 caracteres: {self.codigo_iso}")
        if len(self.moneda_oficial) != 3:
            raise ValueError(f"La moneda oficial debe tener exactamente 3 caracteres: {self.moneda_oficial}")
        if not self.nombre or not self.nombre.strip():
            raise ValueError("El nombre del país es obligatorio.")


@dataclass
class Categoria:
    id_categoria: Optional[int]
    nombre: str
    descripcion: str
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if not self.nombre or not self.nombre.strip():
            raise ValueError("El nombre de la categoría es obligatorio.")
        if not self.descripcion or not self.descripcion.strip():
            raise ValueError("La descripción de la categoría es obligatoria.")


@dataclass
class ProductoImportacion:
    id_producto: Optional[int]
    id_pais_origen: int
    partida_arancelaria: str
    porcentaje_arancel: float

    def __post_init__(self):
        if self.id_pais_origen <= 0:
            raise ValueError("El id_pais_origen debe ser positivo.")
        if not self.partida_arancelaria or not self.partida_arancelaria.strip():
            raise ValueError("La partida arancelaria es obligatoria.")
        if not (0.0 <= self.porcentaje_arancel <= 100.0):
            raise ValueError(f"El porcentaje de arancel debe estar entre 0 y 100: {self.porcentaje_arancel}")


@dataclass
class Producto:
    id_producto: Optional[int]
    sku: str
    nombre: str
    id_categoria: int
    unidad_medida: UnidadMedida
    precio_lista: float
    origen_comercial: OrigenComercial
    estado: EstadoProducto = EstadoProducto.ACTIVO
    importacion: Optional[ProductoImportacion] = None

    def __post_init__(self):
        self.sku = self.sku.strip().upper()
        if not self.sku or len(self.sku) < 3:
            raise ValueError(f"El SKU debe tener al menos 3 caracteres: {self.sku}")
        if not re.match(r'^[A-Z0-9\-_]+$', self.sku):
            raise ValueError(f"El SKU contiene caracteres inválidos: {self.sku}")
        if not self.nombre or not self.nombre.strip():
            raise ValueError("El nombre del producto es obligatorio.")
        if self.id_categoria <= 0:
            raise ValueError("El id_categoria debe ser positivo.")
        if self.precio_lista <= 0:
            raise ValueError(f"El precio de lista debe ser mayor a cero: {self.precio_lista}")
        if not isinstance(self.unidad_medida, UnidadMedida):
            self.unidad_medida = UnidadMedida(self.unidad_medida)
        if not isinstance(self.origen_comercial, OrigenComercial):
            self.origen_comercial = OrigenComercial(self.origen_comercial)

        if self.origen_comercial == OrigenComercial.IMPORTADO and self.importacion is None:
            raise ValueError("Un producto con origen IMPORTADO debe contener información arancelaria de importación.")

    def calcular_precio_final_con_arancel(self) -> float:
        if self.origen_comercial == OrigenComercial.IMPORTADO and self.importacion:
            recargo = self.precio_lista * (self.importacion.porcentaje_arancel / 100.0)
            return round(self.precio_lista + recargo, 2)
        return round(self.precio_lista, 2)

    def esta_disponible_para_venta(self) -> bool:
        return self.estado == EstadoProducto.ACTIVO
