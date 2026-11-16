"""
Interfaces abstractas de repositorios de dominio (Puertos).
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.entities import Empleado, Usuario, AuditoriaAcceso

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
    def listar(self, id_sede: Optional[int] = None) -> List[Empleado]:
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
    def listar(self) -> List[Usuario]:
        pass


class AuditoriaRepositoryInterface(ABC):
    @abstractmethod
    def registrar(self, auditoria: AuditoriaAcceso) -> AuditoriaAcceso:
        pass

    @abstractmethod
    def listar_recientes(self, limite: int = 100) -> List[AuditoriaAcceso]:
        pass

    @abstractmethod
    def listar_por_usuario(self, id_usuario: int) -> List[AuditoriaAcceso]:
        pass
