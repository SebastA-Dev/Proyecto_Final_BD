"""
Entidades de Dominio y Enums para Infraestructura y Sedes.
"""
from dataclasses import dataclass
from datetime import time
from enum import Enum
from typing import Optional

class TipoSede(str, Enum):
    PUNTO_VENTA = "PUNTO_VENTA"
    CENTRO_DISTRIBUCION = "CENTRO_DISTRIBUCION"
    MIXTA = "MIXTA"

class EstadoSede(str, Enum):
    ACTIVA = "ACTIVA"
    INACTIVA = "INACTIVA"

class EstadoGeneral(str, Enum):
    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"

class TipoAlmacen(str, Enum):
    PRINCIPAL = "PRINCIPAL"
    DESPACHO = "DESPACHO"
    CUARENTENA = "CUARENTENA"
    TRANSITO = "TRANSITO"

class TipoZona(str, Enum):
    SECO = "SECO"
    REFRIGERADO = "REFRIGERADO"
    PESADO = "PESADO"
    CUARENTENA = "CUARENTENA"


@dataclass
class Sede:
    id_sede: Optional[int]
    nombre: str
    ciudad: str
    direccion: str
    tipo_sede: TipoSede
    telefono_contacto: str
    estado: EstadoSede = EstadoSede.ACTIVA

    def __post_init__(self):
        if not self.nombre or not self.nombre.strip():
            raise ValueError("El nombre de la sede es obligatorio.")
        if not self.ciudad or not self.ciudad.strip():
            raise ValueError("La ciudad de la sede es obligatoria.")
        if not self.direccion or not self.direccion.strip():
            raise ValueError("La dirección de la sede es obligatoria.")
        if not self.telefono_contacto or not self.telefono_contacto.strip():
            raise ValueError("El teléfono de contacto es obligatorio.")
        if not isinstance(self.tipo_sede, TipoSede):
            self.tipo_sede = TipoSede(self.tipo_sede)

    def esta_activa(self) -> bool:
        return self.estado == EstadoSede.ACTIVA


@dataclass
class HorarioOperacion:
    id_horario: Optional[int]
    id_sede: int
    dia_semana: int  # 1 (Lunes) a 7 (Domingo)
    hora_apertura: time
    hora_cierre: time
    permite_recepcion_carga: bool = True
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if self.id_sede <= 0:
            raise ValueError("El id_sede debe ser positivo.")
        if not (1 <= self.dia_semana <= 7):
            raise ValueError(f"Día de la semana inválido: {self.dia_semana}. Debe estar entre 1 y 7.")
        if self.hora_cierre <= self.hora_apertura:
            raise ValueError(f"La hora de cierre ({self.hora_cierre}) debe ser posterior a la de apertura ({self.hora_apertura}).")


@dataclass
class Almacen:
    id_almacen: Optional[int]
    id_sede: int
    nombre: str
    tipo_almacen: TipoAlmacen
    area_metros_cuadrados: float
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if self.id_sede <= 0:
            raise ValueError("El id_sede debe ser positivo.")
        if not self.nombre or not self.nombre.strip():
            raise ValueError("El nombre del almacén es obligatorio.")
        if self.area_metros_cuadrados <= 0:
            raise ValueError(f"El área del almacén debe ser positiva: {self.area_metros_cuadrados}")
        if not isinstance(self.tipo_almacen, TipoAlmacen):
            self.tipo_almacen = TipoAlmacen(self.tipo_almacen)


@dataclass
class UbicacionAlmacen:
    id_ubicacion: Optional[int]
    id_almacen: int
    codigo_pasillo_estante: str
    tipo_zona: TipoZona
    capacidad_maxima_volumen: float
    estado: EstadoGeneral = EstadoGeneral.ACTIVO

    def __post_init__(self):
        if self.id_almacen <= 0:
            raise ValueError("El id_almacen debe ser positivo.")
        if not self.codigo_pasillo_estante or not self.codigo_pasillo_estante.strip():
            raise ValueError("El código de pasillo/estante es obligatorio.")
        if self.capacidad_maxima_volumen <= 0:
            raise ValueError(f"La capacidad volumétrica debe ser mayor a cero: {self.capacidad_maxima_volumen}")
        if not isinstance(self.tipo_zona, TipoZona):
            self.tipo_zona = TipoZona(self.tipo_zona)
