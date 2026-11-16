"""
Implementación de Repositorio para Reportes Consolidados.
"""
from typing import List, Optional
from ...domain.models.entities import ConsolidadoInventario, ConsolidadoPedidoVenta
from ...domain.repositories.interfaces import ReportesRepositoryInterface
from .models import VwInventariosConsolidadoModel, VwPedidosVentaConsolidadoModel


class DjangoReportesRepository(ReportesRepositoryInterface):
    def obtener_inventarios_consolidados(self, id_sede: Optional[int] = None) -> List[ConsolidadoInventario]:
        qs = VwInventariosConsolidadoModel.objects.all()
        if id_sede is not None:
            qs = qs.filter(id_sede=id_sede)
        return [
            ConsolidadoInventario(
                id_sede=m.id_sede,
                id_almacen=m.id_almacen,
                id_producto=m.id_producto,
                id_ubicacion=m.id_ubicacion,
                existencia_fisica=m.existencia_fisica,
                existencia_reservada=m.existencia_reservada,
                existencia_disponible=m.existencia_disponible,
                stock_minimo=m.stock_minimo,
                fecha_actualizacion=m.fecha_actualizacion
            )
            for m in qs
        ]

    def obtener_pedidos_consolidados(self, id_sede: Optional[int] = None) -> List[ConsolidadoPedidoVenta]:
        qs = VwPedidosVentaConsolidadoModel.objects.all()
        if id_sede is not None:
            qs = qs.filter(id_sede=id_sede)
        return [
            ConsolidadoPedidoVenta(
                id_pedido=str(m.id_pedido),
                id_sede=m.id_sede,
                id_relacion=str(m.id_relacion),
                id_almacen=m.id_almacen,
                id_cliente=m.id_cliente,
                id_direccion_entrega=str(m.id_direccion_entrega),
                id_empleado=m.id_empleado,
                id_despacho=str(m.id_despacho) if m.id_despacho else None,
                fecha_pedido=m.fecha_pedido,
                estado=m.estado,
                total_registrado=float(m.total_registrado),
                rechazo=m.rechazo
            )
            for m in qs
        ]

    def obtener_alertas_stock_minimo(self) -> List[ConsolidadoInventario]:
        items = self.obtener_inventarios_consolidados()
        return [i for i in items if i.esta_bajo_stock_minimo()]
