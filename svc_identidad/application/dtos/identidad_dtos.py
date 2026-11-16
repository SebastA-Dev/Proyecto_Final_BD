"""
DTOs para la capa de aplicación de Identidad y Accesos.
"""
from dataclasses import dataclass
from typing import Optional

@dataclass
class RegistrarEmpleadoDTO:
    id_sede: int
    num_documento: str
    nombre_completo: str
    cargo: str
    correo: str

@dataclass
class EmpleadoResponseDTO:
    id_empleado: int
    id_sede: int
    num_documento: str
    nombre_completo: str
    cargo: str
    correo: str
    estado: str

@dataclass
class CrearUsuarioDTO:
    id_empleado: int
    nombre_usuario: str
    password_plana: str
    rol: str

@dataclass
class UsuarioResponseDTO:
    id_usuario: int
    id_empleado: int
    nombre_usuario: str
    rol: str
    estado: str
    fecha_creacion: str

@dataclass
class LoginDTO:
    nombre_usuario: str
    password_plana: str
    tenant_id: str

@dataclass
class TokenResponseDTO:
    access_token: str
    token_type: str
    expires_in_hours: int
    user_id: int
    username: str
    rol: str
    sede_id: int
    tenant_id: str
