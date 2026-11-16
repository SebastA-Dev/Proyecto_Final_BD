"""
DTOs para la capa de aplicación de Infraestructura y Sedes.
"""
from dataclasses import dataclass
from typing import Optional

@dataclass
class CrearSedeDTO:
    nombre: str
    ciudad: str
    direccion: str
    tipo_sede: str
    telefono_contacto: str

@dataclass
class SedeResponseDTO:
    id_sede: int
    nombre: str
    ciudad: str
    direccion: str
    tipo_sede: str
    telefono_contacto: str
    estado: str

@dataclass
class AsignarHorarioDTO:
    id_sede: int
    dia_semana: int
    hora_apertura: str  # "HH:MM:SS"
    hora_cierre: str
    permite_recepcion_carga: bool = True

@dataclass
class CrearAlmacenDTO:
    id_sede: int
    nombre: str
    tipo_almacen: str
    area_metros_cuadrados: float

@dataclass
class AlmacenResponseDTO:
    id_almacen: int
    id_sede: int
    nombre: str
    tipo_almacen: str
    area_metros_cuadrados: float
    estado: str

@dataclass
class CrearUbicacionDTO:
    id_almacen: int
    codigo_pasillo_estante: str
    tipo_zona: str
    capacidad_maxima_volumen: float

@dataclass
class UbicacionResponseDTO:
    id_ubicacion: int
    id_almacen: int
    codigo_pasillo_estante: str
    tipo_zona: str
    capacidad_maxima_volumen: float
    estado: str
