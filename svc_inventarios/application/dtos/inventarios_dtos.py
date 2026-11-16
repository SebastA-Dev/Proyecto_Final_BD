"""
DTOs para Inventarios y Transferencias.
"""
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class InicializarStockDTO:
    id_sede: int
    id_almacen: int
    id_producto: int
    id_ubicacion: int
    existencia_fisica: int = 0
    stock_minimo: int = 0

@dataclass
class ReservarStockDTO:
    id_sede: int
    id_almacen: int
    id_producto: int
    cantidad: int
    id_relacion: str  # Saga Correlation

@dataclass
class LiberarStockDTO:
    id_sede: int
    id_almacen: int
    id_producto: int
    cantidad: int
    id_relacion: str

@dataclass
class DetalleTransferenciaInputDTO:
    id_producto: int
    cantidad_enviada: int

@dataclass
class CrearTransferenciaDTO:
    id_relacion: str
    id_almacen_origen: int
    id_almacen_destino: int
    id_despacho: str
    items: List[DetalleTransferenciaInputDTO]

@dataclass
class RegistrarAjusteDTO:
    id_sede: int
    id_almacen: int
    id_producto: int
    id_empleado_autoriza: int
    tipo_ajuste: str
    cantidad_ajustada: int
    justificacion: str
