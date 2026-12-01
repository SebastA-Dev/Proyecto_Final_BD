"""
Implementación concreta de repositorios usando Django ORM para Compras.
"""
from typing import List, Optional
import uuid
from ...domain.models.entities import (
    OrdenCompra, DetalleOrdenCompra, RecepcionCompra, DetalleRecepcion,
    EstadoOrdenCompra, EstadoRecepcion
)
from ...domain.repositories.interfaces import (
    OrdenCompraRepositoryInterface, RecepcionCompraRepositoryInterface
)
from .models import (
    OrdenCompraModel, DetalleOrdenCompraModel, RecepcionCompraModel, DetalleRecepcionModel
)

class DjangoOrdenCompraRepository(OrdenCompraRepositoryInterface):
    def _to_entity(self, model: OrdenCompraModel) -> OrdenCompra:
        detalles = [
            DetalleOrdenCompra(
                id_orden_compra=str(d.id_orden_compra_id),
                id_producto=d.id_producto,
                cantidad_solicitada=d.cantidad_solicitada,
                costo_unitario=float(d.costo_unitario)
            )
            for d in model.detalles.all()
        ]
        return OrdenCompra(
            id_orden_compra=str(model.id_orden_compra),
            id_relacion=str(model.id_relacion),
            id_proveedor=model.id_proveedor,
            id_almacen_destino=model.id_almacen_destino,
            id_empleado=model.id_empleado,
            fecha_orden=model.fecha_orden,
            fecha_estimada=model.fecha_estimada,
            estado=EstadoOrdenCompra(model.estado),
            rechazo=model.rechazo,
            detalles=detalles
        )

    def guardar(self, orden: OrdenCompra) -> OrdenCompra:
        oc_uuid = uuid.UUID(orden.id_orden_compra)
        r_uuid = uuid.UUID(orden.id_relacion)

        m, _ = OrdenCompraModel.objects.update_or_create(
            id_orden_compra=oc_uuid,
            defaults={
                'id_relacion': r_uuid,
                'id_proveedor': orden.id_proveedor,
                'id_almacen_destino': orden.id_almacen_destino,
                'id_empleado': orden.id_empleado,
                'fecha_estimada': orden.fecha_estimada,
                'estado': orden.estado.value,
                'rechazo': orden.rechazo
            }
        )

        for d in orden.detalles:
            DetalleOrdenCompraModel.objects.update_or_create(
                id_orden_compra=m,
                id_producto=d.id_producto,
                defaults={
                    'cantidad_solicitada': d.cantidad_solicitada,
                    'costo_unitario': d.costo_unitario
                }
            )

        return self._to_entity(m)

    def buscar_por_id(self, id_orden_compra: str) -> Optional[OrdenCompra]:
        try:
            m = OrdenCompraModel.objects.prefetch_related('detalles').get(id_orden_compra=uuid.UUID(id_orden_compra))
            return self._to_entity(m)
        except (OrdenCompraModel.DoesNotExist, ValueError):
            return None

    def buscar_por_relacion(self, id_relacion: str) -> Optional[OrdenCompra]:
        try:
            m = OrdenCompraModel.objects.prefetch_related('detalles').filter(id_relacion=uuid.UUID(id_relacion)).first()
            return self._to_entity(m) if m else None
        except Exception:
            return None

    def listar(self) -> List[OrdenCompra]:
        return [self._to_entity(m) for m in OrdenCompraModel.objects.prefetch_related('detalles').all()]


class DjangoRecepcionCompraRepository(RecepcionCompraRepositoryInterface):
    def _to_entity(self, model: RecepcionCompraModel) -> RecepcionCompra:
        detalles = [
            DetalleRecepcion(
                id_recepcion=str(d.id_recepcion_id),
                id_producto=d.id_producto,
                cantidad_recibida=d.cantidad_recibida
            )
            for d in model.detalles.all()
        ]
        return RecepcionCompra(
            id_recepcion=str(model.id_recepcion),
            id_relacion=str(model.id_relacion),
            id_orden_compra=str(model.id_orden_compra_id),
            id_despacho=str(model.id_despacho),
            fecha_recepcion=model.fecha_recepcion,
            estado=EstadoRecepcion(model.estado),
            rechazo=model.rechazo,
            detalles=detalles
        )

    def guardar(self, recepcion: RecepcionCompra) -> RecepcionCompra:
        rec_uuid = uuid.UUID(recepcion.id_recepcion)
        r_uuid = uuid.UUID(recepcion.id_relacion)
        oc_uuid = uuid.UUID(recepcion.id_orden_compra)
        d_uuid = uuid.UUID(recepcion.id_despacho)

        m, _ = RecepcionCompraModel.objects.update_or_create(
            id_recepcion=rec_uuid,
            defaults={
                'id_relacion': r_uuid,
                'id_orden_compra_id': oc_uuid,
                'id_despacho': d_uuid,
                'estado': recepcion.estado.value,
                'rechazo': recepcion.rechazo
            }
        )

        for d in recepcion.detalles:
            DetalleRecepcionModel.objects.update_or_create(
                id_recepcion=m,
                id_producto=d.id_producto,
                defaults={
                    'cantidad_recibida': d.cantidad_recibida
                }
            )

        return self._to_entity(m)

    def buscar_por_id(self, id_recepcion: str) -> Optional[RecepcionCompra]:
        try:
            m = RecepcionCompraModel.objects.prefetch_related('detalles').get(id_recepcion=uuid.UUID(id_recepcion))
            return self._to_entity(m)
        except (RecepcionCompraModel.DoesNotExist, ValueError):
            return None

    def listar(self, id_orden_compra: Optional[str] = None, limit: int = 200) -> List[RecepcionCompra]:
        qs = RecepcionCompraModel.objects.prefetch_related('detalles').all()
        if id_orden_compra:
            return self.listar_por_orden(id_orden_compra)
        return [self._to_entity(m) for m in qs.order_by('-fecha_recepcion')[:limit]]

    def listar_por_orden(self, id_orden_compra: str) -> List[RecepcionCompra]:
        try:
            oc_uuid = uuid.UUID(id_orden_compra)
            return [
                self._to_entity(m)
                for m in RecepcionCompraModel.objects.prefetch_related('detalles').filter(id_orden_compra_id=oc_uuid)
            ]
        except Exception:
            return []
