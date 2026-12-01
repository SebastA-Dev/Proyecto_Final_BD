"""
Controladores REST (ViewSets) para Métricas, KPIs y Vistas Consolidadas (IReportesAPI).
"""
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from shared_kernel.infrastructure.rbac import require_table_access
from shared_kernel.infrastructure.redis_pubsub import (
    REPORTES_PUBSUB_CHANNEL,
    ReporteChangeEvent,
    publish_reportes_change,
)

from ...application.services.consultas_avanzadas import (
    CONSULTAS_CATALOGO,
    ejecutar_consulta_avanzada,
)
from ...application.services.reportes_services import ReportesApplicationService
from ...infrastructure.messaging.subscriber import (
    ReportesPubSubSubscriber,
    get_recent_refresh_events,
)
from ...infrastructure.persistence.repositories import DjangoReportesRepository


def _get_service() -> ReportesApplicationService:
    return ReportesApplicationService(reportes_repo=DjangoReportesRepository())


class ReportesVentasViewSet(viewsets.ViewSet):
    """Endpoints de Reportes y KPIs de Ventas para Gerencia."""
    permission_classes = [require_table_access("reportes", "vw_ventas", "SELECT")]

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
    permission_classes = [require_table_access("reportes", "vw_inventarios", "SELECT")]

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
        id_sede = request.query_params.get('id_sede')
        sede_int = int(id_sede) if id_sede else None
        service = _get_service()
        alertas = service.obtener_alertas_stock_critico(id_sede=sede_int)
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


class ReportesAdministrativosViewSet(viewsets.ViewSet):
    """
    Vistas administrativas consolidadas y observabilidad del suscriptor único
    Redis Pub/Sub + Triggers PostgreSQL.
    """

    def get_permissions(self):
        if getattr(self, "action", None) == "refrescar":
            return [require_table_access("reportes", "vw_ventas", "INSERT")()]
        return [require_table_access("reportes", "vw_ventas", "SELECT")()]

    @action(detail=False, methods=["get"])
    def resumen(self, request):
        id_sede = request.query_params.get("id_sede")
        sede_int = int(id_sede) if id_sede else None
        service = _get_service()
        kpis_ventas = service.calcular_kpis_ventas(id_sede=sede_int)
        kpis_inv = service.calcular_kpis_inventarios(id_sede=sede_int)
        eventos = get_recent_refresh_events(limit=10)

        return Response(
            {
                "ventas": {
                    "total_ventas_valor": kpis_ventas.total_ventas_valor,
                    "total_pedidos": kpis_ventas.total_pedidos,
                    "pedidos_confirmados": kpis_ventas.pedidos_confirmados,
                    "pedidos_cancelados": kpis_ventas.pedidos_cancelados,
                    "tasa_rechazo_saga_pct": kpis_ventas.tasa_rechazo_saga_pct,
                    "ventas_por_sede": kpis_ventas.ventas_por_sede,
                },
                "inventarios": {
                    "total_existencia_fisica": kpis_inv.total_existencia_fisica,
                    "total_existencia_reservada": kpis_inv.total_existencia_reservada,
                    "total_existencia_disponible": kpis_inv.total_existencia_disponible,
                    "total_items_registrados": kpis_inv.total_items_registrados,
                    "items_bajo_stock_minimo": kpis_inv.items_bajo_stock_minimo,
                },
                "pubsub_status": {
                    "canal": REPORTES_PUBSUB_CHANNEL,
                    "suscriptor": "svc_reportes",
                    "eventos_recientes": len(eventos),
                    "ultimo_refresco": eventos[0] if eventos else None,
                },
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["get"], url_path="eventos-refresco")
    def eventos_refresco(self, request):
        limite = min(200, max(1, int(request.query_params.get("limite", "30"))))
        return Response(
            {
                "canal": REPORTES_PUBSUB_CHANNEL,
                "eventos": get_recent_refresh_events(limit=limite),
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["post"])
    def refrescar(self, request):
        claims = getattr(request, "auth_claims", None) or {}
        tenant_id = getattr(request, "tenant_id", "default-tenant")
        sede_id = claims.get("sede_id")
        try:
            sede_int = int(sede_id) if sede_id is not None else None
        except (TypeError, ValueError):
            sede_int = None

        event = ReporteChangeEvent(
            servicio="svc_reportes",
            entidad="vistas_administrativas",
            operacion="REFRESH",
            recurso=request.path,
            tenant_id=tenant_id,
            id_sede=sede_int,
            origen="manual_admin",
        )
        publish_reportes_change(
            servicio=event.servicio,
            entidad=event.entidad,
            operacion=event.operacion,
            recurso=event.recurso,
            tenant_id=event.tenant_id,
            id_sede=event.id_sede,
            origen=event.origen,
        )
        record = ReportesPubSubSubscriber().handle_event(event)
        return Response({"refreshed": True, "evento": record}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="consultas-avanzadas")
    def consultas_avanzadas(self, request):
        return Response(CONSULTAS_CATALOGO, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="consultas-avanzadas/ejecutar")
    def ejecutar_consulta(self, request):
        try:
            numero = int(request.query_params.get("numero", "1"))
            sede_raw = request.query_params.get("id_sede")
            id_sede = int(sede_raw) if sede_raw else 1
            comp_raw = request.query_params.get("id_sede_comparar")
            id_sede_comparar = int(comp_raw) if comp_raw else 2
            dias = max(1, int(request.query_params.get("dias", "30")))
            resultado = ejecutar_consulta_avanzada(
                numero=numero,
                id_sede=id_sede,
                id_sede_comparar=id_sede_comparar,
                dias=dias,
            )
            return Response(resultado, status=status.HTTP_200_OK)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
