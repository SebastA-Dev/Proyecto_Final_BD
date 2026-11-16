"""
Controladores REST (ViewSets) para Métricas, KPIs y Vistas Consolidadas (IReportesAPI).
"""
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from ...application.services.reportes_services import ReportesApplicationService
from ...infrastructure.persistence.repositories import DjangoReportesRepository


def _get_service() -> ReportesApplicationService:
    return ReportesApplicationService(reportes_repo=DjangoReportesRepository())


class ReportesVentasViewSet(viewsets.ViewSet):
    """Endpoints de Reportes y KPIs de Ventas para Gerencia y Auditoría."""
    permission_classes = []

    @action(detail=False, methods=['get'])
    def kpis(self, request):
        id_sede = request.query_params.get('id_sede')
        sede_int = int(id_sede) if id_sede else None
        service = _get_service()
        kpis = service.calcular_kpis_ventas(id_sede=sede_int)
        return Response({
            "total_ventas_valor": kpis.total_ventas_valor,
            "total_pedidos": kpis.total_pedidos,
            "pedidos_confirmados": kpis.pedidos_confirmados,
            "pedidos_cancelados": kpis.pedidos_cancelados,
            "tasa_rechazo_saga_pct": kpis.tasa_rechazo_saga_pct,
            "ventas_por_sede": kpis.ventas_por_sede
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def pedidos(self, request):
        id_sede = request.query_params.get('id_sede')
        sede_int = int(id_sede) if id_sede else None
        service = _get_service()
        pedidos = service.listar_pedidos_consolidados(id_sede=sede_int)
        data = [
            {
                "id_pedido": p.id_pedido,
                "id_sede": p.id_sede,
                "id_relacion": p.id_relacion,
                "id_cliente": p.id_cliente,
                "fecha_pedido": p.fecha_pedido.isoformat(),
                "estado": p.estado,
                "total_registrado": p.total_registrado,
                "rechazo": p.rechazo
            }
            for p in pedidos
        ]
        return Response(data, status=status.HTTP_200_OK)


class ReportesInventariosViewSet(viewsets.ViewSet):
    """Endpoints de Consolidación de Inventarios y Alertas Críticas."""
    permission_classes = []

    @action(detail=False, methods=['get'])
    def kpis(self, request):
        id_sede = request.query_params.get('id_sede')
        sede_int = int(id_sede) if id_sede else None
        service = _get_service()
        kpis = service.calcular_kpis_inventarios(id_sede=sede_int)
        return Response({
            "total_existencia_fisica": kpis.total_existencia_fisica,
            "total_existencia_reservada": kpis.total_existencia_reservada,
            "total_existencia_disponible": kpis.total_existencia_disponible,
            "total_items_registrados": kpis.total_items_registrados,
            "items_bajo_stock_minimo": kpis.items_bajo_stock_minimo
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def consolidado(self, request):
        id_sede = request.query_params.get('id_sede')
        sede_int = int(id_sede) if id_sede else None
        service = _get_service()
        items = service.listar_inventarios_consolidados(id_sede=sede_int)
        data = [
            {
                "id_sede": i.id_sede,
                "id_almacen": i.id_almacen,
                "id_producto": i.id_producto,
                "id_ubicacion": i.id_ubicacion,
                "existencia_fisica": i.existencia_fisica,
                "existencia_reservada": i.existencia_reservada,
                "existencia_disponible": i.existencia_disponible,
                "stock_minimo": i.stock_minimo,
                "bajo_stock_minimo": i.esta_bajo_stock_minimo()
            }
            for i in items
        ]
        return Response(data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def alertas(self, request):
        service = _get_service()
        alertas = service.obtener_alertas_stock_critico()
        data = [
            {
                "id_sede": a.id_sede,
                "id_almacen": a.id_almacen,
                "id_producto": a.id_producto,
                "existencia_disponible": a.existencia_disponible,
                "stock_minimo": a.stock_minimo,
                "deficit": a.stock_minimo - a.existencia_disponible
            }
            for a in alertas
        ]
        return Response(data, status=status.HTTP_200_OK)
