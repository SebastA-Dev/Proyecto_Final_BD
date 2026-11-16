"""
Pruebas de Integración para la Persistencia ORM de svc_compras.
"""
from datetime import date, timedelta
import uuid
import pytest

from svc_compras.domain.models.entities import (
    OrdenCompra, DetalleOrdenCompra, RecepcionCompra, DetalleRecepcion,
    EstadoOrdenCompra, EstadoRecepcion
)
from svc_compras.infrastructure.persistence.repositories import (
    DjangoOrdenCompraRepository, DjangoRecepcionCompraRepository
)

@pytest.mark.django_db
class TestPersistenceCompras:
    def test_guardar_y_recuperar_orden_compra(self):
        orden_repo = DjangoOrdenCompraRepository()

        oc_id = str(uuid.uuid4())
        rel_id = str(uuid.uuid4())
        detalles = [
            DetalleOrdenCompra(id_orden_compra=oc_id, id_producto=10, cantidad_solicitada=20, costo_unitario=1500.0),
            DetalleOrdenCompra(id_orden_compra=oc_id, id_producto=20, cantidad_solicitada=5, costo_unitario=3000.0),
        ]
        orden = OrdenCompra(
            id_orden_compra=oc_id,
            id_relacion=rel_id,
            id_proveedor=1,
            id_almacen_destino=1,
            id_empleado=1,
            fecha_orden=date.today(),
            fecha_estimada=date.today() + timedelta(days=7),
            detalles=detalles
        )

        guardada = orden_repo.guardar(orden)
        assert guardada.id_orden_compra == oc_id
        assert guardada.total_orden == 45000.0

        # Recuperar por ID
        recuperada = orden_repo.buscar_por_id(oc_id)
        assert recuperada is not None
        assert recuperada.id_relacion == rel_id
        assert len(recuperada.detalles) == 2
        assert recuperada.total_orden == 45000.0

        # Recuperar por relación
        por_relacion = orden_repo.buscar_por_relacion(rel_id)
        assert por_relacion is not None
        assert por_relacion.id_orden_compra == oc_id

    def test_guardar_y_recuperar_recepcion_compra(self):
        orden_repo = DjangoOrdenCompraRepository()
        rec_repo = DjangoRecepcionCompraRepository()

        # Crear orden previa
        oc_id = str(uuid.uuid4())
        orden = OrdenCompra(
            id_orden_compra=oc_id,
            id_relacion=str(uuid.uuid4()),
            id_proveedor=1,
            id_almacen_destino=1,
            id_empleado=1,
            fecha_orden=date.today(),
            fecha_estimada=date.today() + timedelta(days=3)
        )
        orden_repo.guardar(orden)

        # Crear recepción asociada
        rec_id = str(uuid.uuid4())
        rel_id = str(uuid.uuid4())
        despacho_id = str(uuid.uuid4())
        detalles_rec = [
            DetalleRecepcion(id_recepcion=rec_id, id_producto=10, cantidad_recibida=18)
        ]
        recepcion = RecepcionCompra(
            id_recepcion=rec_id,
            id_relacion=rel_id,
            id_orden_compra=oc_id,
            id_despacho=despacho_id,
            estado=EstadoRecepcion.ACEPTADA_PARCIAL,
            detalles=detalles_rec
        )

        rec_guardada = rec_repo.guardar(recepcion)
        assert rec_guardada.id_recepcion == rec_id

        # Recuperar por ID
        rec_recuperada = rec_repo.buscar_por_id(rec_id)
        assert rec_recuperada is not None
        assert rec_recuperada.id_orden_compra == oc_id
        assert len(rec_recuperada.detalles) == 1
        assert rec_recuperada.detalles[0].cantidad_recibida == 18

        # Listar por orden
        por_orden = rec_repo.listar_por_orden(oc_id)
        assert len(por_orden) == 1
        assert por_orden[0].id_recepcion == rec_id
