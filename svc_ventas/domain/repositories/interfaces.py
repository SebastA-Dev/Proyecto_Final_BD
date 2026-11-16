"""
Interfaces de Repositorio para Ventas, Pagos y Devoluciones (DIP).
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.entities import PedidoVenta, Pago, Devolucion, MotivoDevolucion


class PedidoVentaRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, pedido: PedidoVenta) -> PedidoVenta:
        pass

    @abstractmethod
    def buscar_por_id(self, id_pedido: str, id_sede: Optional[int] = None) -> Optional[PedidoVenta]:
        pass

    @abstractmethod
    def buscar_por_relacion(self, id_relacion: str) -> Optional[PedidoVenta]:
        pass

    @abstractmethod
    def listar(self, id_sede: Optional[int] = None) -> List[PedidoVenta]:
        pass


class PagoRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, pago: Pago) -> Pago:
        pass

    @abstractmethod
    def buscar_por_id(self, id_pago: str, id_sede: Optional[int] = None) -> Optional[Pago]:
        pass

    @abstractmethod
    def listar_por_pedido(self, id_pedido: str) -> List[Pago]:
        pass


class DevolucionRepositoryInterface(ABC):
    @abstractmethod
    def guardar(self, devolucion: Devolucion) -> Devolucion:
        pass

    @abstractmethod
    def buscar_por_id(self, id_devolucion: str) -> Optional[Devolucion]:
        pass

    @abstractmethod
    def listar_motivos(self) -> List[MotivoDevolucion]:
        pass

    @abstractmethod
    def buscar_motivo_por_id(self, id_motivo: int) -> Optional[MotivoDevolucion]:
        pass
