"""
Interfaces de Repositorio para Vistas Analíticas Consolidadas (DIP).
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from ..models.entities import ConsolidadoInventario, ConsolidadoPedidoVenta


class ReportesRepositoryInterface(ABC):
    @abstractmethod
    def obtener_inventarios_consolidados(self, id_sede: Optional[int] = None) -> List[ConsolidadoInventario]:
        pass

    @abstractmethod
    def obtener_pedidos_consolidados(self, id_sede: Optional[int] = None) -> List[ConsolidadoPedidoVenta]:
        pass

    @abstractmethod
    def obtener_alertas_stock_minimo(self, id_sede: Optional[int] = None) -> List[ConsolidadoInventario]:
        pass
