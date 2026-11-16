"""
Interfaces abstractas de repositorio para Inventarios y Transferencias.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.entities import ItemInventario, Transferencia, AjusteInventario

class InventarioRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, item: ItemInventario) -> ItemInventario:
        pass

    @abstractmethod
    def buscar(self, id_sede: int, id_almacen: int, id_producto: int) -> Optional[ItemInventario]:
        pass

    @abstractmethod
    def listar_por_almacen(self, id_almacen: int) -> List[ItemInventario]:
        pass

    @abstractmethod
    def listar_por_sede(self, id_sede: int) -> List[ItemInventario]:
        pass


class TransferenciaRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, transferencia: Transferencia) -> Transferencia:
        pass

    @abstractmethod
    def buscar_por_id(self, id_transferencia: str) -> Optional[Transferencia]:
        pass

    @abstractmethod
    def buscar_por_relacion(self, id_relacion: str) -> Optional[Transferencia]:
        pass

    @abstractmethod
    def listar(self) -> List[Transferencia]:
        pass


class AjusteRepositoryInterface(ABC):
    @abstractmethod
    def registrar(self, ajuste: AjusteInventario) -> AjusteInventario:
        pass

    @abstractmethod
    def listar_por_sede(self, id_sede: int) -> List[AjusteInventario]:
        pass
