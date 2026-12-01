"""
Interfaces abstractas de repositorio para Infraestructura y Sedes.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.entities import Sede, HorarioOperacion, Almacen, UbicacionAlmacen

class SedeRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, sede: Sede) -> Sede:
        pass

    @abstractmethod
    def buscar_por_id(self, id_sede: int) -> Optional[Sede]:
        pass

    @abstractmethod
    def buscar_por_nombre(self, nombre: str) -> Optional[Sede]:
        pass

    @abstractmethod
    def listar(self) -> List[Sede]:
        pass


class HorarioRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, horario: HorarioOperacion) -> HorarioOperacion:
        pass

    @abstractmethod
    def buscar_por_sede_y_dia(self, id_sede: int, dia_semana: int) -> Optional[HorarioOperacion]:
        pass

    @abstractmethod
    def listar_por_sede(self, id_sede: int) -> List[HorarioOperacion]:
        pass


class AlmacenRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, almacen: Almacen) -> Almacen:
        pass

    @abstractmethod
    def buscar_por_id(self, id_almacen: int) -> Optional[Almacen]:
        pass

    @abstractmethod
    def buscar_por_sede_y_nombre(self, id_sede: int, nombre: str) -> Optional[Almacen]:
        pass

    @abstractmethod
    def listar_por_sede(self, id_sede: int) -> List[Almacen]:
        pass

    @abstractmethod
    def listar(self) -> List[Almacen]:
        pass


class UbicacionRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, ubicacion: UbicacionAlmacen) -> UbicacionAlmacen:
        pass

    @abstractmethod
    def buscar_por_id(self, id_ubicacion: int) -> Optional[UbicacionAlmacen]:
        pass

    @abstractmethod
    def buscar_por_almacen_y_codigo(self, id_almacen: int, codigo: str) -> Optional[UbicacionAlmacen]:
        pass

    @abstractmethod
    def listar_por_almacen(self, id_almacen: int) -> List[UbicacionAlmacen]:
        pass
