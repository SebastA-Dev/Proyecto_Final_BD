"""
DTOs para Logística y Transporte.
"""
from dataclasses import dataclass
from typing import Optional

@dataclass
class RegistrarEmpresaTransporteDTO:
    identificacion: str
    razon_social: str
    telefono: str
    correo: str
    es_flota_propia: bool = False

@dataclass
class RegistrarVehiculoDTO:
    id_transportadora: int
    placa: str
    tipo_vehiculo: str
    capacidad_kg: float

@dataclass
class RegistrarConductorDTO:
    id_transportadora: int
    num_documento: str
    nombre_completo: str
    categoria_licencia: str
    telefono: str

@dataclass
class ProgramarDespachoDTO:
    id_relacion: str
    id_vehiculo: int
    id_conductor: int
    numero_guia: str
    tipo_operacion: str
    modalidad_envio: str
    fecha_salida: str  # ISO string
    costo_flete: float = 0.0
