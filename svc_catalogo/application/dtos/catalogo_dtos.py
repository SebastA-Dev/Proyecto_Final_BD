"""
DTOs para la capa de aplicación de Catálogo de Productos.
"""
from dataclasses import dataclass
from typing import Optional

@dataclass
class RegistrarPaisDTO:
    codigo_iso: str
    nombre: str
    moneda_oficial: str

@dataclass
class PaisResponseDTO:
    id_pais: int
    codigo_iso: str
    nombre: str
    moneda_oficial: str
    estado: str

@dataclass
class CrearCategoriaDTO:
    nombre: str
    descripcion: str

@dataclass
class CategoriaResponseDTO:
    id_categoria: int
    nombre: str
    descripcion: str
    estado: str

@dataclass
class ImportacionInputDTO:
    id_pais_origen: int
    partida_arancelaria: str
    porcentaje_arancel: float

@dataclass
class CrearProductoDTO:
    sku: str
    nombre: str
    id_categoria: int
    unidad_medida: str
    precio_lista: float
    origen_comercial: str
    importacion: Optional[ImportacionInputDTO] = None

@dataclass
class ProductoResponseDTO:
    id_producto: int
    sku: str
    nombre: str
    id_categoria: int
    unidad_medida: str
    precio_lista: float
    origen_comercial: str
    estado: str
    precio_final_arancelado: float
    arancel_info: Optional[dict] = None
