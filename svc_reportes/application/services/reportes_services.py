"""
Servicio de Aplicación para Reportes Ejecutivos y Métricas Corporativas (Gerencia y Auditoría).
"""
from typing import List, Optional
from ...domain.models.entities import (
    ConsolidadoInventario, ConsolidadoPedidoVenta, KpisVentas, KpisInventarios
)
from ...domain.repositories.interfaces import ReportesRepositoryInterface


class ReportesApplicationService:
    def __init__(self, reportes_repo: ReportesRepositoryInterface):
        self.reportes_repo = reportes_repo

    def calcular_kpis_ventas(self, id_sede: Optional[int] = None) -> KpisVentas:
        pedidos = self.reportes_repo.obtener_pedidos_consolidados(id_sede=id_sede)
        return KpisVentas.calcular(pedidos)

    def calcular_kpis_inventarios(self, id_sede: Optional[int] = None) -> KpisInventarios:
        items = self.reportes_repo.obtener_inventarios_consolidados(id_sede=id_sede)
        return KpisInventarios.calcular(items)

    def obtener_alertas_stock_critico(self, id_sede: Optional[int] = None) -> List[ConsolidadoInventario]:
        return self.reportes_repo.obtener_alertas_stock_minimo(id_sede=id_sede)

    def listar_pedidos_consolidados(self, id_sede: Optional[int] = None) -> List[ConsolidadoPedidoVenta]:
        return self.reportes_repo.obtener_pedidos_consolidados(id_sede=id_sede)

    def listar_inventarios_consolidados(self, id_sede: Optional[int] = None) -> List[ConsolidadoInventario]:
        return self.reportes_repo.obtener_inventarios_consolidados(id_sede=id_sede)
