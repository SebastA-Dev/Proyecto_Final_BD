"""
Controladores REST (ViewSets) para Ventas, Pagos y Devoluciones (IVentasAPI).
"""
from django.db import IntegrityError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from shared_kernel.infrastructure.rbac import method_table_permission, require_table_access

from ..serializers.ventas_serializers import (
    CrearPedidoSerializer, RegistrarPagoSerializer, RegistrarDevolucionSerializer
)
from ...application.services.ventas_services import VentasApplicationService
from ...application.dtos.ventas_dtos import (
    CrearPedidoDTO, DetallePedidoInputDTO,
    RegistrarPagoDTO, RegistrarDevolucionDTO, DetalleDevolucionInputDTO
)
from ...infrastructure.persistence.models import PedidoVentaModel, PagoModel, DevolucionModel
from ...infrastructure.persistence.repositories import (
    DjangoPedidoVentaRepository, DjangoPagoRepository, DjangoDevolucionRepository
)
from ...domain.exceptions.exceptions import (
    PedidoNoEncontradoException, PagoInvalidoException,
    EstadoInvalidoException, DevolucionNoEncontradaException
)


def _get_service() -> VentasApplicationService:
    return VentasApplicationService(
        pedido_repo=DjangoPedidoVentaRepository(),
        pago_repo=DjangoPagoRepository(),
        devolucion_repo=DjangoDevolucionRepository()
    )


class PedidoVentaViewSet(viewsets.ViewSet):
    """Endpoints para el Ciclo de Vida de Pedidos B2B y Sagas Transaccionales."""
    permission_classes = [method_table_permission("ventas", "pedidos_venta")]

    def list(self, request):
        id_sede = request.query_params.get('id_sede')
        sede_int = int(id_sede) if id_sede else None
        repo = DjangoPedidoVentaRepository()
        pedidos = repo.listar(id_sede=sede_int)
        data = [
            {
                "id_pedido": p.id_pedido,
                "id_sede": p.id_sede,
                "id_relacion": p.id_relacion,
                "id_cliente": p.id_cliente,
                "fecha_pedido": p.fecha_pedido.isoformat(),
                "estado": p.estado.value,
                "total_registrado": p.total_registrado,
                "rechazo": p.rechazo
            }
            for p in pedidos
        ]
        return Response(data, status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        id_sede = request.query_params.get('id_sede')
        sede_int = int(id_sede) if id_sede else None
        repo = DjangoPedidoVentaRepository()
        p = repo.buscar_por_id(pk, id_sede=sede_int)
        if not p:
            return Response({"error": f"Pedido '{pk}' no encontrado."}, status=status.HTTP_404_NOT_FOUND)

        detalles = [
            {
                "id_producto": d.id_producto,
                "id_sede": d.id_sede,
                "cantidad": d.cantidad,
                "precio_unitario": d.precio_unitario,
                "subtotal": d.subtotal
            }
            for d in p.detalles
        ]
        return Response({
            "id_pedido": p.id_pedido,
            "id_sede": p.id_sede,
            "id_relacion": p.id_relacion,
            "id_almacen": p.id_almacen,
            "id_cliente": p.id_cliente,
            "id_direccion_entrega": p.id_direccion_entrega,
            "id_empleado": p.id_empleado,
            "id_despacho": p.id_despacho,
            "fecha_pedido": p.fecha_pedido.isoformat(),
            "estado": p.estado.value,
            "total_registrado": p.total_registrado,
            "rechazo": p.rechazo,
            "detalles": detalles
        }, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = CrearPedidoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            items_dtos = [
                DetallePedidoInputDTO(
                    id_producto=i["id_producto"],
                    cantidad=i["cantidad"],
                    precio_unitario=float(i["precio_unitario"])
                )
                for i in serializer.validated_data["items"]
            ]
            dto = CrearPedidoDTO(
                id_sede=serializer.validated_data["id_sede"],
                id_relacion=str(serializer.validated_data["id_relacion"]),
                id_almacen=serializer.validated_data["id_almacen"],
                id_cliente=serializer.validated_data["id_cliente"],
                id_direccion_entrega=str(serializer.validated_data["id_direccion_entrega"]),
                id_empleado=serializer.validated_data["id_empleado"],
                items=items_dtos
            )
            res = service.crear_pedido(dto)
            return Response({
                "id_pedido": res.id_pedido,
                "id_sede": res.id_sede,
                "id_relacion": res.id_relacion,
                "total_registrado": res.total_registrado,
                "estado": res.estado.value,
                "rechazo": res.rechazo
            }, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def confirmar(self, request, pk=None):
        id_sede = request.data.get('id_sede')
        sede_int = int(id_sede) if id_sede else None
        service = _get_service()
        try:
            res = service.confirmar_pedido(pk, sede_int)
            return Response({"id_pedido": res.id_pedido, "estado": res.estado.value}, status=status.HTTP_200_OK)
        except PedidoNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], permission_classes=[require_table_access("ventas", "pedidos_venta", "UPDATE")])
    def rollback(self, request):
        """Compensación transaccional Saga mediante id_relacion."""
        id_relacion = request.data.get('id_relacion')
        if not id_relacion:
            return Response({"error": "id_relacion es obligatorio para rollback."}, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        res = service.ejecutar_rollback_compensacion(str(id_relacion))
        if not res:
            return Response({"error": f"No se encontró pedido con id_relacion {id_relacion}"}, status=status.HTTP_404_NOT_FOUND)
        return Response({
            "id_pedido": res.id_pedido,
            "id_relacion": res.id_relacion,
            "estado": res.estado.value,
            "rechazo": res.rechazo
        }, status=status.HTTP_200_OK)

    def partial_update(self, request, pk=None):
        try:
            obj = PedidoVentaModel.objects.get(id_pedido=pk)
        except (PedidoVentaModel.DoesNotExist, ValueError):
            return Response({"error": "Pedido no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        for field in ("estado", "total_registrado", "rechazo"):
            if field in request.data and request.data[field] is not None:
                setattr(obj, field, request.data[field])
        if "id_despacho" in request.data:
            obj.id_despacho = request.data["id_despacho"] or None
        try:
            obj.save()
        except IntegrityError as e:
            return Response({"error": f"Conflicto de integridad: {e}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_pedido": str(obj.id_pedido),
            "id_sede": obj.id_sede,
            "id_relacion": str(obj.id_relacion),
            "id_almacen": obj.id_almacen,
            "id_cliente": obj.id_cliente,
            "id_direccion_entrega": str(obj.id_direccion_entrega),
            "id_empleado": obj.id_empleado,
            "id_despacho": str(obj.id_despacho) if obj.id_despacho else None,
            "fecha_pedido": obj.fecha_pedido.isoformat(),
            "estado": obj.estado,
            "total_registrado": float(obj.total_registrado),
            "rechazo": obj.rechazo,
        })

    def destroy(self, request, pk=None):
        try:
            obj = PedidoVentaModel.objects.get(id_pedido=pk)
        except (PedidoVentaModel.DoesNotExist, ValueError):
            return Response({"error": "Pedido no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj.delete()
        except IntegrityError:
            return Response(
                {"error": "No se puede eliminar el pedido porque tiene pagos o devoluciones asociadas."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"deleted": True}, status=status.HTTP_200_OK)


class PagoViewSet(viewsets.ViewSet):
    """Endpoints de Registro y Confirmación de Pagos."""
    permission_classes = [method_table_permission("ventas", "pagos")]

    def list(self, request):
        id_pedido = request.query_params.get('id_pedido')
        repo = DjangoPagoRepository()
        pagos = repo.listar_por_pedido(id_pedido) if id_pedido else repo.listar()
        data = [
            {
                "id_pago": p.id_pago,
                "id_pedido": p.id_pedido,
                "id_sede": p.id_sede,
                "valor": p.valor,
                "medio_pago": p.medio_pago.value,
                "estado": p.estado.value,
                "fecha_pago": p.fecha_pago.isoformat(),
                "rechazo": p.rechazo
            }
            for p in pagos
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = RegistrarPagoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = RegistrarPagoDTO(
                id_pedido=str(serializer.validated_data["id_pedido"]),
                id_sede=serializer.validated_data["id_sede"],
                valor=float(serializer.validated_data["valor"]),
                medio_pago=serializer.validated_data["medio_pago"]
            )
            res = service.registrar_pago(dto)
            return Response({
                "id_pago": res.id_pago,
                "id_pedido": res.id_pedido,
                "valor": res.valor,
                "medio_pago": res.medio_pago.value,
                "estado": res.estado.value,
                "rechazo": res.rechazo
            }, status=status.HTTP_201_CREATED)
        except PedidoNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except PagoInvalidoException as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        try:
            obj = PagoModel.objects.get(id_pago=pk)
        except (PagoModel.DoesNotExist, ValueError):
            return Response({"error": "Pago no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        for field in ("valor", "medio_pago", "estado", "rechazo"):
            if field in request.data and request.data[field] is not None:
                setattr(obj, field, request.data[field])
        try:
            obj.save()
        except IntegrityError as e:
            return Response({"error": f"Conflicto de integridad: {e}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_pago": str(obj.id_pago),
            "id_pedido": str(obj.pedido_id),
            "id_sede": obj.id_sede,
            "valor": float(obj.valor),
            "medio_pago": obj.medio_pago,
            "estado": obj.estado,
            "fecha_pago": obj.fecha_pago.isoformat(),
            "rechazo": obj.rechazo,
        })

    def destroy(self, request, pk=None):
        try:
            obj = PagoModel.objects.get(id_pago=pk)
        except (PagoModel.DoesNotExist, ValueError):
            return Response({"error": "Pago no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj.delete()
        except IntegrityError:
            return Response(
                {"error": "No se puede eliminar el pago por restricción de integridad."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"deleted": True}, status=status.HTTP_200_OK)


class DevolucionViewSet(viewsets.ViewSet):
    """Endpoints de Devoluciones y Reversión de Mercancía."""
    permission_classes = [method_table_permission("ventas", "devoluciones")]

    def list(self, request):
        id_sede = request.query_params.get('id_sede')
        sede_int = int(id_sede) if id_sede else None
        repo = DjangoDevolucionRepository()
        devoluciones = repo.listar(id_sede=sede_int)
        data = [
            {
                "id_devolucion": d.id_devolucion,
                "id_relacion": d.id_relacion,
                "id_pedido": d.id_pedido,
                "id_sede": d.id_sede,
                "id_motivo": d.id_motivo,
                "fecha_devolucion": d.fecha_solicitud.isoformat(),
                "estado": d.estado.value,
                "rechazo": d.rechazo,
            }
            for d in devoluciones
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = RegistrarDevolucionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            items_dtos = [
                DetalleDevolucionInputDTO(
                    id_producto=i["id_producto"],
                    cantidad=i["cantidad"],
                    condicion_producto=i["condicion_producto"]
                )
                for i in serializer.validated_data["items"]
            ]
            dto = RegistrarDevolucionDTO(
                id_relacion=str(serializer.validated_data["id_relacion"]),
                id_pedido=str(serializer.validated_data["id_pedido"]),
                id_sede=serializer.validated_data["id_sede"],
                id_motivo=serializer.validated_data["id_motivo"],
                items=items_dtos
            )
            res = service.registrar_devolucion(dto)
            return Response({
                "id_devolucion": res.id_devolucion,
                "id_pedido": res.id_pedido,
                "id_relacion": res.id_relacion,
                "estado": res.estado.value,
                "rechazo": res.rechazo
            }, status=status.HTTP_201_CREATED)
        except PedidoNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        try:
            obj = DevolucionModel.objects.get(id_devolucion=pk)
        except (DevolucionModel.DoesNotExist, ValueError):
            return Response({"error": "Devolución no encontrada"}, status=status.HTTP_404_NOT_FOUND)
        for field in ("estado", "rechazo"):
            if field in request.data and request.data[field] is not None:
                setattr(obj, field, request.data[field])
        if "id_motivo" in request.data and request.data["id_motivo"] is not None:
            obj.motivo_id = int(request.data["id_motivo"])
        try:
            obj.save()
        except IntegrityError as e:
            return Response({"error": f"Conflicto de integridad: {e}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_devolucion": str(obj.id_devolucion),
            "id_relacion": str(obj.id_relacion),
            "id_pedido": str(obj.pedido_id),
            "id_sede": obj.id_sede,
            "id_motivo": obj.motivo_id,
            "fecha_devolucion": obj.fecha_solicitud.isoformat(),
            "estado": obj.estado,
            "rechazo": obj.rechazo,
        })

    def destroy(self, request, pk=None):
        try:
            obj = DevolucionModel.objects.get(id_devolucion=pk)
        except (DevolucionModel.DoesNotExist, ValueError):
            return Response({"error": "Devolución no encontrada"}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj.delete()
        except IntegrityError:
            return Response(
                {"error": "No se puede eliminar la devolución porque tiene detalles asociados."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"deleted": True}, status=status.HTTP_200_OK)
