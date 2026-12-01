"""
Controladores REST (ViewSets) para Compras y Abastecimiento (IComprasAPI).
"""
from django.db import IntegrityError
from rest_framework import status, viewsets
from rest_framework.response import Response
from shared_kernel.infrastructure.rbac import method_table_permission, require_table_access

from ..serializers.compras_serializers import (
    OrdenCompraSerializer, RecepcionCompraSerializer
)
from ...application.services.compras_services import ComprasApplicationService
from ...application.dtos.compras_dtos import (
    EmitirOrdenCompraDTO, DetalleOrdenInputDTO,
    RegistrarRecepcionDTO, DetalleRecepcionInputDTO
)
from ...infrastructure.persistence.models import OrdenCompraModel, RecepcionCompraModel
from ...infrastructure.persistence.repositories import (
    DjangoOrdenCompraRepository, DjangoRecepcionCompraRepository
)
from ...domain.exceptions.exceptions import (
    OrdenCompraNoEncontradaException, RecepcionNoEncontradaException,
    FechaInvalidaException, ViolacionUnicidadException
)

def _get_service() -> ComprasApplicationService:
    return ComprasApplicationService(
        orden_repo=DjangoOrdenCompraRepository(),
        recepcion_repo=DjangoRecepcionCompraRepository()
    )


class OrdenCompraViewSet(viewsets.ViewSet):
    """Endpoints de Emisión y Consulta de Órdenes de Compra."""
    permission_classes = [method_table_permission("compras", "ordenes_compra")]

    def list(self, request):
        repo = DjangoOrdenCompraRepository()
        ordenes = repo.listar()
        data = [
            {
                "id_orden_compra": o.id_orden_compra,
                "id_relacion": o.id_relacion,
                "id_proveedor": o.id_proveedor,
                "id_almacen_destino": o.id_almacen_destino,
                "id_empleado": o.id_empleado,
                "fecha_orden": o.fecha_orden.isoformat(),
                "fecha_estimada": o.fecha_estimada.isoformat(),
                "total_orden": o.total_orden,
                "estado": o.estado.value,
                "rechazo": o.rechazo
            }
            for o in ordenes
        ]
        return Response(data, status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        repo = DjangoOrdenCompraRepository()
        o = repo.buscar_por_id(pk)
        if not o:
            return Response({"error": f"Orden de compra '{pk}' no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        detalles = [
            {
                "id_producto": d.id_producto,
                "cantidad_solicitada": d.cantidad_solicitada,
                "costo_unitario": d.costo_unitario,
                "subtotal": d.subtotal
            }
            for d in o.detalles
        ]
        return Response({
            "id_orden_compra": o.id_orden_compra,
            "id_relacion": o.id_relacion,
            "id_proveedor": o.id_proveedor,
            "id_almacen_destino": o.id_almacen_destino,
            "id_empleado": o.id_empleado,
            "fecha_orden": o.fecha_orden.isoformat(),
            "fecha_estimada": o.fecha_estimada.isoformat(),
            "total_orden": o.total_orden,
            "estado": o.estado.value,
            "rechazo": o.rechazo,
            "detalles": detalles
        }, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = OrdenCompraSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            items_dtos = [
                DetalleOrdenInputDTO(
                    id_producto=i["id_producto"],
                    cantidad_solicitada=i["cantidad_solicitada"],
                    costo_unitario=float(i["costo_unitario"])
                )
                for i in serializer.validated_data["items"]
            ]
            dto = EmitirOrdenCompraDTO(
                id_relacion=str(serializer.validated_data["id_relacion"]),
                id_proveedor=serializer.validated_data["id_proveedor"],
                id_almacen_destino=serializer.validated_data["id_almacen_destino"],
                id_empleado=serializer.validated_data["id_empleado"],
                fecha_estimada=serializer.validated_data["fecha_estimada"].isoformat(),
                items=items_dtos
            )
            res = service.emitir_orden(dto)
            return Response({
                "id_orden_compra": res.id_orden_compra,
                "id_relacion": res.id_relacion,
                "total_orden": res.total_orden,
                "estado": res.estado.value,
                "rechazo": res.rechazo
            }, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        try:
            obj = OrdenCompraModel.objects.get(id_orden_compra=pk)
        except (OrdenCompraModel.DoesNotExist, ValueError):
            return Response({"error": "Orden de compra no encontrada"}, status=status.HTTP_404_NOT_FOUND)
        for field in ("id_proveedor", "id_almacen_destino", "id_empleado", "fecha_estimada", "estado", "rechazo"):
            if field in request.data and request.data[field] is not None:
                setattr(obj, field, request.data[field])
        try:
            obj.save()
        except IntegrityError as e:
            return Response({"error": f"Conflicto de integridad: {e}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_orden_compra": str(obj.id_orden_compra),
            "id_relacion": str(obj.id_relacion),
            "id_proveedor": obj.id_proveedor,
            "id_almacen_destino": obj.id_almacen_destino,
            "id_empleado": obj.id_empleado,
            "fecha_orden": obj.fecha_orden.isoformat(),
            "fecha_estimada": obj.fecha_estimada.isoformat(),
            "estado": obj.estado,
            "rechazo": obj.rechazo,
        })

    def destroy(self, request, pk=None):
        try:
            obj = OrdenCompraModel.objects.get(id_orden_compra=pk)
        except (OrdenCompraModel.DoesNotExist, ValueError):
            return Response({"error": "Orden de compra no encontrada"}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj.delete()
        except IntegrityError:
            return Response(
                {"error": "No se puede eliminar la orden de compra porque tiene recepciones asociadas."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"deleted": True}, status=status.HTTP_200_OK)


class RecepcionCompraViewSet(viewsets.ViewSet):
    """Endpoints de Recepción en Rampa (Coordinador Saga Compras -> Inventarios)."""
    permission_classes = [method_table_permission("compras", "recepciones_compra")]

    def list(self, request):
        orden_id = request.query_params.get("id_orden_compra") or None
        repo = DjangoRecepcionCompraRepository()
        recepciones = repo.listar(id_orden_compra=orden_id)
        data = [
            {
                "id_recepcion": r.id_recepcion,
                "id_relacion": r.id_relacion,
                "id_orden_compra": r.id_orden_compra,
                "id_despacho": r.id_despacho,
                "fecha_recepcion": r.fecha_recepcion.isoformat(),
                "estado": r.estado.value,
                "rechazo": r.rechazo,
            }
            for r in recepciones
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = RecepcionCompraSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            items_dtos = [
                DetalleRecepcionInputDTO(
                    id_producto=i["id_producto"],
                    cantidad_recibida=i["cantidad_recibida"]
                )
                for i in serializer.validated_data["items"]
            ]
            dto = RegistrarRecepcionDTO(
                id_relacion=str(serializer.validated_data["id_relacion"]),
                id_orden_compra=str(serializer.validated_data["id_orden_compra"]),
                id_despacho=str(serializer.validated_data["id_despacho"]),
                estado=serializer.validated_data["estado"],
                items=items_dtos
            )
            res = service.registrar_recepcion(dto)
            return Response({
                "id_recepcion": res.id_recepcion,
                "id_orden_compra": res.id_orden_compra,
                "id_relacion": res.id_relacion,
                "estado": res.estado.value,
                "rechazo": res.rechazo
            }, status=status.HTTP_201_CREATED)
        except OrdenCompraNoEncontradaException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        try:
            obj = RecepcionCompraModel.objects.get(id_recepcion=pk)
        except (RecepcionCompraModel.DoesNotExist, ValueError):
            return Response({"error": "Recepción no encontrada"}, status=status.HTTP_404_NOT_FOUND)
        for field in ("estado", "rechazo"):
            if field in request.data and request.data[field] is not None:
                setattr(obj, field, request.data[field])
        if "id_despacho" in request.data and request.data["id_despacho"]:
            obj.id_despacho = request.data["id_despacho"]
        try:
            obj.save()
        except IntegrityError as e:
            return Response({"error": f"Conflicto de integridad: {e}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_recepcion": str(obj.id_recepcion),
            "id_relacion": str(obj.id_relacion),
            "id_orden_compra": str(obj.id_orden_compra_id),
            "id_despacho": str(obj.id_despacho),
            "fecha_recepcion": obj.fecha_recepcion.isoformat(),
            "estado": obj.estado,
            "rechazo": obj.rechazo,
        })

    def destroy(self, request, pk=None):
        try:
            obj = RecepcionCompraModel.objects.get(id_recepcion=pk)
        except (RecepcionCompraModel.DoesNotExist, ValueError):
            return Response({"error": "Recepción no encontrada"}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj.delete()
        except IntegrityError:
            return Response(
                {"error": "No se puede eliminar la recepción porque tiene detalles asociados."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"deleted": True}, status=status.HTTP_200_OK)
