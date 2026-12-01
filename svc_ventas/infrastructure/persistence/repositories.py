"""
Implementación de Repositorios para Ventas con Django ORM.
"""
from typing import List, Optional
import uuid

from ...domain.models.entities import (
    PedidoVenta, DetallePedido, Pago, Devolucion, DetalleDevolucion, MotivoDevolucion,
    EstadoPedido, MedioPago, EstadoPago, EstadoDevolucion, CondicionProducto, TipoMotivo
)
from ...domain.repositories.interfaces import (
    PedidoVentaRepositoryInterface, PagoRepositoryInterface, DevolucionRepositoryInterface
)
from .models import (
    PedidoVentaModel, DetallePedidoModel, PagoModel,
    MotivoDevolucionModel, DevolucionModel, DetalleDevolucionModel
)


class DjangoPedidoVentaRepository(PedidoVentaRepositoryInterface):
    def guardar(self, pedido: PedidoVenta) -> PedidoVenta:
        ped_model, _ = PedidoVentaModel.objects.update_or_create(
            id_pedido=uuid.UUID(pedido.id_pedido),
            defaults={
                'id_sede': pedido.id_sede,
                'id_relacion': uuid.UUID(pedido.id_relacion),
                'id_almacen': pedido.id_almacen,
                'id_cliente': pedido.id_cliente,
                'id_direccion_entrega': uuid.UUID(pedido.id_direccion_entrega),
                'id_empleado': pedido.id_empleado,
                'id_despacho': uuid.UUID(pedido.id_despacho) if pedido.id_despacho else None,
                'fecha_pedido': pedido.fecha_pedido,
                'estado': pedido.estado.value,
                'total_registrado': pedido.total_registrado,
                'rechazo': pedido.rechazo,
            }
        )

        if pedido.detalles:
            DetallePedidoModel.objects.filter(pedido=ped_model).delete()
            for d in pedido.detalles:
                DetallePedidoModel.objects.create(
                    pedido=ped_model,
                    id_sede=d.id_sede,
                    id_producto=d.id_producto,
                    cantidad=d.cantidad,
                    precio_unitario=d.precio_unitario
                )
        return self._to_entity(ped_model)

    def buscar_por_id(self, id_pedido: str, id_sede: Optional[int] = None) -> Optional[PedidoVenta]:
        try:
            query = {'id_pedido': uuid.UUID(id_pedido)}
            if id_sede is not None:
                query['id_sede'] = id_sede
            model = PedidoVentaModel.objects.get(**query)
            return self._to_entity(model)
        except (PedidoVentaModel.DoesNotExist, ValueError):
            return None

    def buscar_por_relacion(self, id_relacion: str) -> Optional[PedidoVenta]:
        try:
            model = PedidoVentaModel.objects.filter(id_relacion=uuid.UUID(id_relacion)).first()
            return self._to_entity(model) if model else None
        except (PedidoVentaModel.DoesNotExist, ValueError):
            return None

    def listar(self, id_sede: Optional[int] = None) -> List[PedidoVenta]:
        qs = PedidoVentaModel.objects.all()
        if id_sede is not None:
            qs = qs.filter(id_sede=id_sede)
        return [self._to_entity(m) for m in qs.order_by('-fecha_pedido')]

    def _to_entity(self, m: PedidoVentaModel) -> PedidoVenta:
        detalles = [
            DetallePedido(
                id_pedido=str(d.pedido_id),
                id_sede=d.id_sede,
                id_producto=d.id_producto,
                cantidad=d.cantidad,
                precio_unitario=float(d.precio_unitario)
            )
            for d in m.detalles.all()
        ]
        return PedidoVenta(
            id_pedido=str(m.id_pedido),
            id_sede=m.id_sede,
            id_relacion=str(m.id_relacion),
            id_almacen=m.id_almacen,
            id_cliente=m.id_cliente,
            id_direccion_entrega=str(m.id_direccion_entrega),
            id_empleado=m.id_empleado,
            total_registrado=float(m.total_registrado),
            id_despacho=str(m.id_despacho) if m.id_despacho else None,
            fecha_pedido=m.fecha_pedido,
            estado=EstadoPedido(m.estado),
            rechazo=m.rechazo,
            detalles=detalles
        )


class DjangoPagoRepository(PagoRepositoryInterface):
    def guardar(self, pago: Pago) -> Pago:
        model, _ = PagoModel.objects.update_or_create(
            id_pago=uuid.UUID(pago.id_pago),
            defaults={
                'pedido_id': uuid.UUID(pago.id_pedido),
                'id_sede': pago.id_sede,
                'fecha_pago': pago.fecha_pago,
                'valor': pago.valor,
                'medio_pago': pago.medio_pago.value,
                'estado': pago.estado.value,
                'rechazo': pago.rechazo,
            }
        )
        return self._to_entity(model)

    def buscar_por_id(self, id_pago: str, id_sede: Optional[int] = None) -> Optional[Pago]:
        try:
            query = {'id_pago': uuid.UUID(id_pago)}
            if id_sede is not None:
                query['id_sede'] = id_sede
            model = PagoModel.objects.get(**query)
            return self._to_entity(model)
        except (PagoModel.DoesNotExist, ValueError):
            return None

    def listar(self, limit: int = 200) -> List[Pago]:
        models = PagoModel.objects.all().order_by('-fecha_pago')[:limit]
        return [self._to_entity(m) for m in models]

    def listar_por_pedido(self, id_pedido: str) -> List[Pago]:
        try:
            models = PagoModel.objects.filter(pedido_id=uuid.UUID(id_pedido))
            return [self._to_entity(m) for m in models]
        except (ValueError, Exception):
            return []

    def _to_entity(self, m: PagoModel) -> Pago:
        return Pago(
            id_pago=str(m.id_pago),
            id_pedido=str(m.pedido_id),
            id_sede=m.id_sede,
            valor=float(m.valor),
            medio_pago=MedioPago(m.medio_pago),
            estado=EstadoPago(m.estado),
            fecha_pago=m.fecha_pago,
            rechazo=m.rechazo
        )


class DjangoDevolucionRepository(DevolucionRepositoryInterface):
    def guardar(self, devolucion: Devolucion) -> Devolucion:
        dev_model, _ = DevolucionModel.objects.update_or_create(
            id_devolucion=uuid.UUID(devolucion.id_devolucion),
            defaults={
                'id_relacion': uuid.UUID(devolucion.id_relacion),
                'pedido_id': uuid.UUID(devolucion.id_pedido),
                'id_sede': devolucion.id_sede,
                'motivo_id': devolucion.id_motivo,
                'fecha_solicitud': devolucion.fecha_solicitud,
                'estado': devolucion.estado.value,
                'rechazo': devolucion.rechazo,
            }
        )

        if devolucion.detalles:
            DetalleDevolucionModel.objects.filter(devolucion=dev_model).delete()
            for d in devolucion.detalles:
                DetalleDevolucionModel.objects.create(
                    devolucion=dev_model,
                    id_producto=d.id_producto,
                    cantidad=d.cantidad,
                    condicion_producto=d.condicion_producto.value
                )
        return self._to_entity(dev_model)

    def buscar_por_id(self, id_devolucion: str) -> Optional[Devolucion]:
        try:
            m = DevolucionModel.objects.get(id_devolucion=uuid.UUID(id_devolucion))
            return self._to_entity(m)
        except (DevolucionModel.DoesNotExist, ValueError):
            return None

    def listar(self, id_sede: Optional[int] = None, limit: int = 200) -> List[Devolucion]:
        qs = DevolucionModel.objects.prefetch_related('detalles').all()
        if id_sede is not None:
            qs = qs.filter(id_sede=id_sede)
        return [self._to_entity(m) for m in qs.order_by('-fecha_solicitud')[:limit]]

    def listar_motivos(self) -> List[MotivoDevolucion]:
        return [
            MotivoDevolucion(
                id_motivo=m.id_motivo,
                codigo_motivo=m.codigo_motivo,
                tipo_motivo=TipoMotivo(m.tipo_motivo),
                descripcion=m.descripcion,
                afecta_inventario_disponible=m.afecta_inventario_disponible,
                estado=m.estado
            )
            for m in MotivoDevolucionModel.objects.all()
        ]

    def buscar_motivo_por_id(self, id_motivo: int) -> Optional[MotivoDevolucion]:
        try:
            m = MotivoDevolucionModel.objects.get(id_motivo=id_motivo)
            return MotivoDevolucion(
                id_motivo=m.id_motivo,
                codigo_motivo=m.codigo_motivo,
                tipo_motivo=TipoMotivo(m.tipo_motivo),
                descripcion=m.descripcion,
                afecta_inventario_disponible=m.afecta_inventario_disponible,
                estado=m.estado
            )
        except MotivoDevolucionModel.DoesNotExist:
            return None

    def _to_entity(self, m: DevolucionModel) -> Devolucion:
        detalles = [
            DetalleDevolucion(
                id_devolucion=str(d.devolucion_id),
                id_producto=d.id_producto,
                cantidad=d.cantidad,
                condicion_producto=CondicionProducto(d.condicion_producto)
            )
            for d in m.detalles.all()
        ]
        return Devolucion(
            id_devolucion=str(m.id_devolucion),
            id_relacion=str(m.id_relacion),
            id_pedido=str(m.pedido_id),
            id_sede=m.id_sede,
            id_motivo=m.motivo_id,
            fecha_solicitud=m.fecha_solicitud,
            estado=EstadoDevolucion(m.estado),
            rechazo=m.rechazo,
            detalles=detalles
        )
