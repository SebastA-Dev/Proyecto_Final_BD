"""
Implementación de Repositorio para Reportes Consolidados.
Soporta modo federado multi-BD (9 proyectos Supabase vía connections['inventarios'] / ['ventas'])
y modo vista consolidada local (vw_inventarios_consolidado / vw_pedidos_venta_consolidado).
"""
from datetime import date, datetime
from typing import List, Optional
from django.conf import settings
from django.db import connections

from ...domain.models.entities import ConsolidadoInventario, ConsolidadoPedidoVenta
from ...domain.repositories.interfaces import ReportesRepositoryInterface
from .models import VwInventariosConsolidadoModel, VwPedidosVentaConsolidadoModel


def _to_date(val) -> date:
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    return date.today()


class DjangoReportesRepository(ReportesRepositoryInterface):
    def obtener_inventarios_consolidados(self, id_sede: Optional[int] = None) -> List[ConsolidadoInventario]:
        if "inventarios" in settings.DATABASES:
            sql = (
                "SELECT id_sede, id_almacen, id_producto, id_ubicacion, "
                "existencia_fisica, existencia_reservada, "
                "(existencia_fisica - existencia_reservada) AS existencia_disponible, "
                "stock_minimo, fecha_actualizacion "
                "FROM inventarios"
            )
            params: List = []
            if id_sede is not None:
                sql += " WHERE id_sede = %s"
                params.append(id_sede)

            with connections["inventarios"].cursor() as cursor:
                cursor.execute(sql, params)
                rows = cursor.fetchall()

            return [
                ConsolidadoInventario(
                    id_sede=row[0],
                    id_almacen=row[1],
                    id_producto=row[2],
                    id_ubicacion=row[3],
                    existencia_fisica=row[4],
                    existencia_reservada=row[5],
                    existencia_disponible=row[6],
                    stock_minimo=row[7],
                    fecha_actualizacion=_to_date(row[8]),
                )
                for row in rows
            ]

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
                fecha_actualizacion=m.fecha_actualizacion,
            )
            for m in qs
        ]

    def obtener_pedidos_consolidados(self, id_sede: Optional[int] = None) -> List[ConsolidadoPedidoVenta]:
        if "ventas" in settings.DATABASES:
            sql = (
                "SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, "
                "id_direccion_entrega, id_empleado, id_despacho, fecha_pedido, "
                "estado, total_registrado, rechazo "
                "FROM pedidos_venta"
            )
            params: List = []
            if id_sede is not None:
                sql += " WHERE id_sede = %s"
                params.append(id_sede)

            with connections["ventas"].cursor() as cursor:
                cursor.execute(sql, params)
                rows = cursor.fetchall()

            return [
                ConsolidadoPedidoVenta(
                    id_pedido=str(row[0]),
                    id_sede=row[1],
                    id_relacion=str(row[2]),
                    id_almacen=row[3],
                    id_cliente=row[4],
                    id_direccion_entrega=str(row[5]),
                    id_empleado=row[6],
                    id_despacho=str(row[7]) if row[7] else None,
                    fecha_pedido=_to_date(row[8]),
                    estado=row[9],
                    total_registrado=float(row[10]),
                    rechazo=bool(row[11]),
                )
                for row in rows
            ]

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
                rechazo=m.rechazo,
            )
            for m in qs
        ]

    def obtener_alertas_stock_minimo(self, id_sede: Optional[int] = None) -> List[ConsolidadoInventario]:
        items = self.obtener_inventarios_consolidados(id_sede=id_sede)
        return [i for i in items if i.esta_bajo_stock_minimo()]
