"""
DTOs para la capa de aplicación de Identidad y Accesos.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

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
    refresh_token: str = ""
    expires_in_seconds: int = 1800
    politicas: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerfilResponseDTO:
    user_id: int
    username: str
    rol: str
    estado_usuario: str
    tenant_id: str
    id_empleado: int
    id_sede: int
    num_documento: str
    nombre_completo: str
    cargo: str
    correo: str
    estado_empleado: str
    fecha_creacion: str
    politicas: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ActualizarPerfilDTO:
    nombre_completo: Optional[str] = None
    correo: Optional[str] = None


@dataclass
class CambiarPasswordDTO:
    current_password: str
    new_password: str


@dataclass
class ActualizarEmpleadoDTO:
    id_sede: Optional[int] = None
    nombre_completo: Optional[str] = None
    cargo: Optional[str] = None
    correo: Optional[str] = None
    estado: Optional[str] = None


@dataclass
class ActualizarUsuarioDTO:
    rol: Optional[str] = None
    estado: Optional[str] = None
    password_plana: Optional[str] = None


@dataclass
class SolicitarResetPasswordDTO:
    correo: str


@dataclass
class ConfirmarResetPasswordDTO:
    token: str
    new_password: str
