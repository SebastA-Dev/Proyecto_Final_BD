"""
Interfaces abstractas de repositorios de dominio (Puertos).
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional
from ..models.entities import (
    Empleado, Usuario, AuditoriaAcceso, SesionUsuario, PasswordResetToken, Rol, RolTablaRegla
)

class EmpleadoRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, empleado: Empleado) -> Empleado:
        pass

    @abstractmethod
    def buscar_por_id(self, id_empleado: int) -> Optional[Empleado]:
        pass

    @abstractmethod
    def buscar_por_documento(self, num_documento: str) -> Optional[Empleado]:
        pass

    @abstractmethod
    def buscar_por_correo(self, correo: str) -> Optional[Empleado]:
        pass

    @abstractmethod
    def listar(
        self,
        id_sede: Optional[int] = None,
        estado: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Empleado]:
        pass


class UsuarioRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, usuario: Usuario) -> Usuario:
        pass

    @abstractmethod
    def buscar_por_id(self, id_usuario: int) -> Optional[Usuario]:
        pass

    @abstractmethod
    def buscar_por_nombre_usuario(self, nombre_usuario: str) -> Optional[Usuario]:
        pass

    @abstractmethod
    def buscar_por_empleado(self, id_empleado: int) -> Optional[Usuario]:
        pass

    @abstractmethod
    def listar(
        self,
        rol: Optional[str] = None,
        estado: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Usuario]:
        pass

    @abstractmethod
    def contar_admins_activos(self) -> int:
        pass


class AuditoriaRepositoryInterface(ABC):
    @abstractmethod
    def registrar(self, auditoria: AuditoriaAcceso) -> AuditoriaAcceso:
        pass

    @abstractmethod
    def listar_recientes(
        self,
        limite: int = 100,
        id_usuario: Optional[int] = None,
        accion: Optional[str] = None,
        objeto: Optional[str] = None,
        fecha_desde: Optional[datetime] = None,
        fecha_hasta: Optional[datetime] = None,
    ) -> List[AuditoriaAcceso]:
        pass

    @abstractmethod
    def listar_por_usuario(self, id_usuario: int) -> List[AuditoriaAcceso]:
        pass


class RolRepositoryInterface(ABC):
    @abstractmethod
    def listar_roles(self) -> List[Rol]:
        pass

    @abstractmethod
    def buscar_rol_por_id(self, id_rol: int) -> Optional[Rol]:
        pass

    @abstractmethod
    def buscar_rol_por_codigo(self, codigo: str) -> Optional[Rol]:
        pass

    @abstractmethod
    def guardar_rol(self, rol: Rol) -> Rol:
        pass

    @abstractmethod
    def eliminar_rol(self, id_rol: int) -> None:
        pass

    @abstractmethod
    def contar_usuarios_por_rol_codigo(self, codigo: str) -> int:
        pass

    @abstractmethod
    def asignar_politicas(
        self,
        id_rol: int,
        esquemas: dict[str, str],
        tablas: List[RolTablaRegla],
    ) -> Rol:
        pass

    @abstractmethod
    def obtener_politicas_por_rol_codigo(self, codigo: str) -> Optional[dict]:
        pass


class SesionRepositoryInterface(ABC):
    @abstractmethod
    def crear(self, sesion: SesionUsuario) -> SesionUsuario:
        pass

    @abstractmethod
    def buscar_por_token_hash(self, token_hash: str) -> Optional[SesionUsuario]:
        pass

    @abstractmethod
    def revocar(self, id_sesion: str, when: datetime) -> None:
        pass

    @abstractmethod
    def revocar_todas_por_usuario(self, id_usuario: int, when: datetime) -> int:
        pass


class PasswordResetRepositoryInterface(ABC):
    @abstractmethod
    def crear(self, reset_token: PasswordResetToken) -> PasswordResetToken:
        pass

    @abstractmethod
    def buscar_por_token_hash(self, token_hash: str) -> Optional[PasswordResetToken]:
        pass

    @abstractmethod
    def marcar_usado(self, id_token: str, when: datetime) -> None:
        pass

    @abstractmethod
    def invalidar_activos_por_usuario(self, id_usuario: int, when: datetime) -> int:
        pass
