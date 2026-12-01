"""
Controladores REST (ViewSets y APIViews) para Inventarios y Transferencias (IInventariosAPI).
"""
from rest_framework import status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from shared_kernel.infrastructure.rbac import method_table_permission, require_table_access

from ..serializers.inventarios_serializers import (
    ItemInventarioSerializer, ReservarStockSerializer,
    LiberarStockSerializer, TransferenciaSerializer, AjusteInventarioSerializer
)
from ...application.services.inventarios_services import InventariosApplicationService
from ...application.dtos.inventarios_dtos import (
    InicializarStockDTO, ReservarStockDTO, LiberarStockDTO,
    CrearTransferenciaDTO, DetalleTransferenciaInputDTO, RegistrarAjusteDTO
)
from ...infrastructure.persistence.repositories import (
    DjangoInventarioRepository, DjangoTransferenciaRepository, DjangoAjusteRepository
)
from ...domain.exceptions.exceptions import (
    StockInsuficienteException, ItemInventarioNoEncontradoException,
    TransferenciaNoEncontradaException, ViolacionUnicidadException
)

def _get_service() -> InventariosApplicationService:
    return InventariosApplicationService(
        inventario_repo=DjangoInventarioRepository(),
        transferencia_repo=DjangoTransferenciaRepository(),
        ajuste_repo=DjangoAjusteRepository()
    )


class InventarioViewSet(viewsets.ViewSet):
    """Endpoints de Consulta e Inicialización de Stock."""
    permission_classes = [method_table_permission("inventarios", "inventarios")]

    def list(self, request):
        repo = DjangoInventarioRepository()
        sede_id = request.query_params.get("id_sede")
        alm_id = request.query_params.get("id_almacen")

        if alm_id:
            items = repo.listar_por_almacen(int(alm_id))
        else:
            default_sede = int((getattr(request, "auth_claims", None) or {}).get("sede_id") or 1)
            target_sede = int(sede_id) if sede_id else default_sede
            items = repo.listar_por_sede(target_sede)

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
                "fecha_actualizacion": i.fecha_actualizacion.isoformat()
            }
            for i in items
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = ItemInventarioSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = InicializarStockDTO(
                id_sede=serializer.validated_data["id_sede"],
                id_almacen=serializer.validated_data["id_almacen"],
                id_producto=serializer.validated_data["id_producto"],
                id_ubicacion=serializer.validated_data["id_ubicacion"],
                existencia_fisica=serializer.validated_data.get("existencia_fisica", 0),
                stock_minimo=serializer.validated_data.get("stock_minimo", 0)
            )
            res = service.inicializar_stock(dto)
            return Response({
                "id_sede": res.id_sede,
                "id_almacen": res.id_almacen,
                "id_producto": res.id_producto,
                "id_ubicacion": res.id_ubicacion,
                "existencia_fisica": res.existencia_fisica,
                "existencia_reservada": res.existencia_reservada,
                "existencia_disponible": res.existencia_disponible,
                "stock_minimo": res.stock_minimo,
                "fecha_actualizacion": res.fecha_actualizacion.isoformat()
            }, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ReservarStockAPIView(APIView):
    """POST /api/v1/inventarios/reservar/ - Paso Saga Ventas -> Reserva Stock."""
    permission_classes = [require_table_access("inventarios", "inventarios", "UPDATE")]

    def post(self, request):
        serializer = ReservarStockSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = ReservarStockDTO(
                id_sede=serializer.validated_data["id_sede"],
                id_almacen=serializer.validated_data["id_almacen"],
                id_producto=serializer.validated_data["id_producto"],
                cantidad=serializer.validated_data["cantidad"],
                id_relacion=str(serializer.validated_data["id_relacion"])
            )
            res = service.reservar_stock(dto)
            return Response({
                "id_producto": res.id_producto,
                "existencia_fisica": res.existencia_fisica,
                "existencia_reservada": res.existencia_reservada,
                "existencia_disponible": res.existencia_disponible,
                "id_relacion": dto.id_relacion,
                "estado_reserva": "CONFIRMADA"
            }, status=status.HTTP_200_OK)
        except StockInsuficienteException as e:
            return Response({"error": str(e), "rechazo": True}, status=status.HTTP_409_CONFLICT)
        except ItemInventarioNoEncontradoException as e:
            return Response({"error": str(e), "rechazo": True}, status=status.HTTP_404_NOT_FOUND)


class LiberarStockAPIView(APIView):
    """POST /api/v1/inventarios/liberar/ - Rollback Saga Compensación."""
    permission_classes = [require_table_access("inventarios", "inventarios", "UPDATE")]

    def post(self, request):
        serializer = LiberarStockSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = LiberarStockDTO(
                id_sede=serializer.validated_data["id_sede"],
                id_almacen=serializer.validated_data["id_almacen"],
                id_producto=serializer.validated_data["id_producto"],
                cantidad=serializer.validated_data["cantidad"],
                id_relacion=str(serializer.validated_data["id_relacion"])
            )
            res = service.liberar_reserva(dto)
            return Response({
                "id_producto": res.id_producto,
                "existencia_fisica": res.existencia_fisica,
                "existencia_reservada": res.existencia_reservada,
                "existencia_disponible": res.existencia_disponible,
                "id_relacion": dto.id_relacion,
                "estado_reserva": "LIBERADA"
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class TransferenciaViewSet(viewsets.ViewSet):
    """Endpoints de Transferencias entre Bodegas."""
    permission_classes = [method_table_permission("inventarios", "transferencias")]

    def list(self, request):
        repo = DjangoTransferenciaRepository()
        transferencias = repo.listar()
        data = [
            {
                "id_transferencia": t.id_transferencia,
                "id_relacion": t.id_relacion,
                "id_almacen_origen": t.id_almacen_origen,
                "id_almacen_destino": t.id_almacen_destino,
                "id_despacho": t.id_despacho,
                "fecha_solicitud": t.fecha_solicitud.isoformat(),
                "estado": t.estado.value,
                "rechazo": t.rechazo
            }
            for t in transferencias
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = TransferenciaSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            items_dtos = [
                DetalleTransferenciaInputDTO(
                    id_producto=item["id_producto"],
                    cantidad_enviada=item["cantidad_enviada"]
                )
                for item in serializer.validated_data["items"]
            ]
            dto = CrearTransferenciaDTO(
                id_relacion=str(serializer.validated_data["id_relacion"]),
                id_almacen_origen=serializer.validated_data["id_almacen_origen"],
                id_almacen_destino=serializer.validated_data["id_almacen_destino"],
                id_despacho=str(serializer.validated_data["id_despacho"]),
                items=items_dtos
            )
            res = service.crear_transferencia(dto)
            return Response({
                "id_transferencia": res.id_transferencia,
                "id_relacion": res.id_relacion,
                "estado": res.estado.value,
                "rechazo": res.rechazo
            }, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class AjusteViewSet(viewsets.ViewSet):
    """Endpoints de Ajustes de Inventario Autorizados."""
    permission_classes = [method_table_permission("inventarios", "ajustes_inventario")]

    def list(self, request):
        sede_id = request.query_params.get("id_sede")
        default_sede = int((getattr(request, "auth_claims", None) or {}).get("sede_id") or 1)
        target_sede = int(sede_id) if sede_id else default_sede
        repo = DjangoAjusteRepository()
        ajustes = repo.listar_por_sede(target_sede)
        data = [
            {
                "id_ajuste": a.id_ajuste,
                "id_sede": a.id_sede,
                "id_almacen": a.id_almacen,
                "id_producto": a.id_producto,
                "tipo_ajuste": a.tipo_ajuste.value,
                "cantidad_ajustada": a.cantidad_ajustada,
                "justificacion": a.justificacion,
                "fecha_ajuste": a.fecha_ajuste.isoformat(),
                "estado": a.estado.value
            }
            for a in ajustes
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = AjusteInventarioSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = RegistrarAjusteDTO(**serializer.validated_data)
            res = service.aplicar_ajuste(dto)
            return Response({
                "id_ajuste": res.id_ajuste,
                "id_sede": res.id_sede,
                "id_producto": res.id_producto,
                "tipo_ajuste": res.tipo_ajuste.value,
                "cantidad_ajustada": res.cantidad_ajustada,
                "estado": res.estado.value
            }, status=status.HTTP_201_CREATED)
        except (ItemInventarioNoEncontradoException, StockInsuficienteException) as e:
            return Response({"error": str(e)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
