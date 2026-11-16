"""
Interfaces abstractas de repositorio para Compras y Abastecimiento.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.entities import OrdenCompra, RecepcionCompra

class OrdenCompraRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, orden: OrdenCompra) -> OrdenCompra:
        pass

    @abstractmethod
    def buscar_por_id(self, id_orden_compra: str) -> Optional[OrdenCompra]:
        pass

    @abstractmethod
    def buscar_por_relacion(self, id_relacion: str) -> Optional[OrdenCompra]:
        pass

    @abstractmethod
    def listar(self) -> List[OrdenCompra]:
        pass


class RecepcionCompraRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, recepcion: RecepcionCompra) -> RecepcionCompra:
        pass

    @abstractmethod
    def buscar_por_id(self, id_recepcion: str) -> Optional[RecepcionCompra]:
        pass

    @abstractmethod
    def listar_por_orden(self, id_orden_compra: str) -> List[RecepcionCompra]:
        pass
