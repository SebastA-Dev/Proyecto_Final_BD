"""
Implementación concreta de repositorios usando Django ORM para Inventarios.
"""
from typing import List, Optional
import uuid
from ...domain.models.entities import (
    ItemInventario, Transferencia, DetalleTransferencia, AjusteInventario,
    EstadoTransferencia, TipoAjuste, EstadoAjuste
)
from ...domain.repositories.interfaces import (
    InventarioRepositoryInterface, TransferenciaRepositoryInterface, AjusteRepositoryInterface
)
from .models import ItemInventarioModel, TransferenciaModel, DetalleTransferenciaModel, AjusteInventarioModel

class DjangoInventarioRepository(InventarioRepositoryInterface):
    def _to_entity(self, model: ItemInventarioModel) -> ItemInventario:
        return ItemInventario(
            id_sede=model.id_sede,
            id_almacen=model.id_almacen,
            id_producto=model.id_producto,
            id_ubicacion=model.id_ubicacion,
            existencia_fisica=model.existencia_fisica,
            existencia_reservada=model.existencia_reservada,
            stock_minimo=model.stock_minimo,
            fecha_actualizacion=model.fecha_actualizacion
        )

    def guardar(self, item: ItemInventario) -> ItemInventario:
        m, _ = ItemInventarioModel.objects.update_or_create(
            id_sede=item.id_sede,
            id_almacen=item.id_almacen,
            id_producto=item.id_producto,
            defaults={
                'id_ubicacion': item.id_ubicacion,
                'existencia_fisica': item.existencia_fisica,
                'existencia_reservada': item.existencia_reservada,
                'stock_minimo': item.stock_minimo
            }
        )
        return self._to_entity(m)

    def buscar(self, id_sede: int, id_almacen: int, id_producto: int) -> Optional[ItemInventario]:
        try:
            m = ItemInventarioModel.objects.get(id_sede=id_sede, id_almacen=id_almacen, id_producto=id_producto)
            return self._to_entity(m)
        except ItemInventarioModel.DoesNotExist:
            return None

    def listar_por_almacen(self, id_almacen: int) -> List[ItemInventario]:
        return [self._to_entity(m) for m in ItemInventarioModel.objects.filter(id_almacen=id_almacen)]

    def listar_por_sede(self, id_sede: int) -> List[ItemInventario]:
        return [self._to_entity(m) for m in ItemInventarioModel.objects.filter(id_sede=id_sede)]


class DjangoTransferenciaRepository(TransferenciaRepositoryInterface):
    def _to_entity(self, model: TransferenciaModel) -> Transferencia:
        items = [
            DetalleTransferencia(
                id_transferencia=str(d.id_transferencia_id),
                id_producto=d.id_producto,
                cantidad_enviada=d.cantidad_enviada,
                cantidad_recibida=d.cantidad_recibida
            )
            for d in model.detalles.all()
        ]
        return Transferencia(
            id_transferencia=str(model.id_transferencia),
            id_relacion=str(model.id_relacion),
            id_almacen_origen=model.id_almacen_origen,
            id_almacen_destino=model.id_almacen_destino,
            id_despacho=str(model.id_despacho),
            fecha_solicitud=model.fecha_solicitud,
            fecha_despacho=model.fecha_despacho,
            fecha_recepcion=model.fecha_recepcion,
            estado=EstadoTransferencia(model.estado),
            rechazo=model.rechazo,
            items=items
        )

    def guardar(self, transferencia: Transferencia) -> Transferencia:
        t_uuid = uuid.UUID(transferencia.id_transferencia)
        r_uuid = uuid.UUID(transferencia.id_relacion)
        d_uuid = uuid.UUID(transferencia.id_despacho)

        m, _ = TransferenciaModel.objects.update_or_create(
            id_transferencia=t_uuid,
            defaults={
                'id_relacion': r_uuid,
                'id_almacen_origen': transferencia.id_almacen_origen,
                'id_almacen_destino': transferencia.id_almacen_destino,
                'id_despacho': d_uuid,
                'fecha_despacho': transferencia.fecha_despacho,
                'fecha_recepcion': transferencia.fecha_recepcion,
                'estado': transferencia.estado.value,
                'rechazo': transferencia.rechazo
            }
        )

        for item in transferencia.items:
            DetalleTransferenciaModel.objects.update_or_create(
                id_transferencia=m,
                id_producto=item.id_producto,
                defaults={
                    'cantidad_enviada': item.cantidad_enviada,
                    'cantidad_recibida': item.cantidad_recibida
                }
            )

        return self._to_entity(m)

    def buscar_por_id(self, id_transferencia: str) -> Optional[Transferencia]:
        try:
            m = TransferenciaModel.objects.prefetch_related('detalles').get(id_transferencia=uuid.UUID(id_transferencia))
            return self._to_entity(m)
        except (TransferenciaModel.DoesNotExist, ValueError):
            return None

    def buscar_por_relacion(self, id_relacion: str) -> Optional[Transferencia]:
        try:
            m = TransferenciaModel.objects.prefetch_related('detalles').filter(id_relacion=uuid.UUID(id_relacion)).first()
            return self._to_entity(m) if m else None
        except Exception:
            return None

    def listar(self) -> List[Transferencia]:
        return [self._to_entity(m) for m in TransferenciaModel.objects.prefetch_related('detalles').all()]


class DjangoAjusteRepository(AjusteRepositoryInterface):
    def registrar(self, ajuste: AjusteInventario) -> AjusteInventario:
        m = AjusteInventarioModel.objects.create(
            id_ajuste=uuid.UUID(ajuste.id_ajuste),
            id_sede=ajuste.id_sede,
            id_almacen=ajuste.id_almacen,
            id_producto=ajuste.id_producto,
            id_empleado_autoriza=ajuste.id_empleado_autoriza,
            tipo_ajuste=ajuste.tipo_ajuste.value,
            cantidad_ajustada=ajuste.cantidad_ajustada,
            justificacion=ajuste.justificacion,
            estado=ajuste.estado.value,
            rechazo=ajuste.rechazo
        )
        return AjusteInventario(
            id_ajuste=str(m.id_ajuste),
            id_sede=m.id_sede,
            id_almacen=m.id_almacen,
            id_producto=m.id_producto,
            id_empleado_autoriza=m.id_empleado_autoriza,
            tipo_ajuste=TipoAjuste(m.tipo_ajuste),
            cantidad_ajustada=m.cantidad_ajustada,
            justificacion=m.justificacion,
            fecha_ajuste=m.fecha_ajuste,
            estado=EstadoAjuste(m.estado),
            rechazo=m.rechazo
        )

    def listar_por_sede(self, id_sede: int) -> List[AjusteInventario]:
        return [
            AjusteInventario(
                id_ajuste=str(m.id_ajuste),
                id_sede=m.id_sede,
                id_almacen=m.id_almacen,
                id_producto=m.id_producto,
                id_empleado_autoriza=m.id_empleado_autoriza,
                tipo_ajuste=TipoAjuste(m.tipo_ajuste),
                cantidad_ajustada=m.cantidad_ajustada,
                justificacion=m.justificacion,
                fecha_ajuste=m.fecha_ajuste,
                estado=EstadoAjuste(m.estado),
                rechazo=m.rechazo
            )
            for m in AjusteInventarioModel.objects.filter(id_sede=id_sede)
        ]
