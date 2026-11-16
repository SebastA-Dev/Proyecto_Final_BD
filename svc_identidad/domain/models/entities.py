"""
Entidades de Dominio y Enums para Identidad y Accesos.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import re
from typing import Optional
import uuid

class EstadoEmpleado(str, Enum):
    ACTIVO = "ACTIVO"
    SUSPENDIDO = "SUSPENDIDO"
    RETIRADO = "RETIRADO"

class RolUsuario(str, Enum):
    ADMINISTRADOR = "ADMINISTRADOR"
    GERENCIA = "GERENCIA"
    RESPONSABLE_INVENTARIO = "RESPONSABLE_INVENTARIO"
    RESPONSABLE_COMPRAS = "RESPONSABLE_COMPRAS"
    VENDEDOR = "VENDEDOR"
    AUDITOR = "AUDITOR"

class EstadoUsuario(str, Enum):
    ACTIVO = "ACTIVO"
    BLOQUEADO = "BLOQUEADO"
    INACTIVO = "INACTIVO"

# TODO: Mirar viabilidad de dejar esto, debido a que los roles ya estan en BD. Al crear un usuario se asigna el rol directamente desde su 
# registro
class AccionAuditoria(str, Enum):
    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    LOGIN = "LOGIN"
    ACCESO_DENEGADO = "ACCESO_DENEGADO"


# TODO: En esta dataclass agregar a empleado su rol, luego de eso asignar directamente ese estado dentro de la creacion en BD
# de tal forma que la BD se encargue de validar el rol
@dataclass
class Empleado:
    """Entidad Empleado asignado a una Sede."""
    id_empleado: Optional[int]
    id_sede: int
    num_documento: str
    nombre_completo: str
    cargo: str
    correo: str
    estado: EstadoEmpleado = EstadoEmpleado.ACTIVO

    def __post_init__(self):
        if not self.num_documento or not self.num_documento.strip():
            raise ValueError("El número de documento es obligatorio.")
        if not self.nombre_completo or not self.nombre_completo.strip():
            raise ValueError("El nombre completo es obligatorio.")
        if not self.correo or "@" not in self.correo:
            raise ValueError("El correo electrónico no tiene un formato válido.")
        if self.id_sede <= 0:
            raise ValueError("El id_sede debe ser un identificador positivo.")

    def esta_activo(self) -> bool:
        return self.estado == EstadoEmpleado.ACTIVO

    def suspender(self):
        self.estado = EstadoEmpleado.SUSPENDIDO

    def retirar(self):
        self.estado = EstadoEmpleado.RETIRADO

    def reactivar(self):
        self.estado = EstadoEmpleado.ACTIVO


@dataclass
class Usuario:
    """Entidad Usuario para autenticación y autorización RBAC (1:1 con Empleado)."""
    id_usuario: Optional[int]
    id_empleado: int
    nombre_usuario: str
    password_hash: str
    rol: RolUsuario
    estado: EstadoUsuario = EstadoUsuario.ACTIVO
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self):
        if not self.nombre_usuario or len(self.nombre_usuario.strip()) < 3:
            raise ValueError("El nombre de usuario debe tener al menos 3 caracteres.")
        if not self.password_hash:
            raise ValueError("El hash de contraseña es obligatorio.")
        if not isinstance(self.rol, RolUsuario):
            try:
                self.rol = RolUsuario(self.rol)
            except ValueError as exc:
                raise ValueError(f"Rol no permitido: {self.rol}") from exc

    def puede_iniciar_sesion(self) -> bool:
        return self.estado == EstadoUsuario.ACTIVO

    def bloquear(self):
        self.estado = EstadoUsuario.BLOQUEADO

    def activar(self):
        self.estado = EstadoUsuario.ACTIVO

    def desactivar(self):
        self.estado = EstadoUsuario.INACTIVO


@dataclass
class AuditoriaAcceso:
    """Entidad de registro forense inmutable (UUIDv7)."""
    id_auditoria: str
    id_usuario: int
    accion: AccionAuditoria
    objeto_consultado: str
    fecha_hora: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self):
        if not self.id_auditoria:
            self.id_auditoria = str(uuid.uuid4())
        if not self.objeto_consultado:
            raise ValueError("El objeto consultado no puede ser vacío.")
        if not isinstance(self.accion, AccionAuditoria):
            self.accion = AccionAuditoria(self.accion)
