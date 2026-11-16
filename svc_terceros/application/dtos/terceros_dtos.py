"""
DTOs para Gestión de Terceros.
"""
from dataclasses import dataclass
from typing import Optional

@dataclass
class RegistrarProveedorDTO:
    identificacion: str
    razon_social: str
    id_pais: int
    ciudad: str
    correo: str
    telefono: str

@dataclass
class AsociarProductoProveedorDTO:
    id_producto: int
    id_proveedor: int
    costo_referencia: float
    plazo_entrega_dias: int

@dataclass
class CrearSegmentoDTO:
    nombre_segmento: str
    porcentaje_descuento_base: float
    dias_plazo_maximo: int

@dataclass
class DatosInternacionalesDTO:
    id_pais_residencia: int
    codigo_tax_id: str
    incoterm_habitual: str
    exento_impuestos: bool = True

@dataclass
class RegistrarClienteDTO:
    id_segmento: int
    tipo_documento: str
    num_documento: str
    nombre_completo: str
    correo: str
    telefono: str
    ambito_cliente: str
    cupo_credito: float = 0.0
    datos_internacionales: Optional[DatosInternacionalesDTO] = None

@dataclass
class RegistrarDireccionDTO:
    id_cliente: int
    ciudad: str
    direccion_entrega: str
    nombre_sucursal: str
    es_principal: bool = False
