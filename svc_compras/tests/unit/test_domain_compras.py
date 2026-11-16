"""
Pruebas Unitarias para el Dominio y Capa de Aplicación de svc_compras.
"""
from datetime import date, timedelta
import uuid
import pytest
from unittest.mock import MagicMock

from svc_compras.domain.models.entities import (
    OrdenCompra, DetalleOrdenCompra, RecepcionCompra, DetalleRecepcion,
    EstadoOrdenCompra, EstadoRecepcion
)
from svc_compras.domain.exceptions.exceptions import (
    OrdenCompraNoEncontradaException, RecepcionNoEncontradaException
)
from svc_compras.application.services.compras_services import ComprasApplicationService
from svc_compras.application.dtos.compras_dtos import (
    EmitirOrdenCompraDTO, DetalleOrdenInputDTO,
    RegistrarRecepcionDTO, DetalleRecepcionInputDTO
)


class TestOrdenCompraDomain:
    def test_creacion_detalle_orden_valido_y_subtotal(self):
        detalle = DetalleOrdenCompra(
            id_orden_compra=str(uuid.uuid4()),
            id_producto=101,
            cantidad_solicitada=5,
            costo_unitario=25000.0
        )
        assert detalle.id_producto == 101
        assert detalle.cantidad_solicitada == 5
        assert detalle.costo_unitario == 25000.0
        assert detalle.subtotal == 125000.0

    def test_detalle_orden_invalido_lanza_error(self):
        with pytest.raises(ValueError, match="id_producto debe ser positivo"):
            DetalleOrdenCompra(
                id_orden_compra=str(uuid.uuid4()),
                id_producto=0,
                cantidad_solicitada=5,
                costo_unitario=25000.0
            )

        with pytest.raises(ValueError, match="cantidad solicitada debe ser positiva"):
            DetalleOrdenCompra(
                id_orden_compra=str(uuid.uuid4()),
                id_producto=1,
                cantidad_solicitada=0,
                costo_unitario=25000.0
            )

    def test_orden_compra_calculo_total_y_fechas(self):
        oc_id = str(uuid.uuid4())
        d1 = DetalleOrdenCompra(id_orden_compra=oc_id, id_producto=1, cantidad_solicitada=2, costo_unitario=1000.0)
        d2 = DetalleOrdenCompra(id_orden_compra=oc_id, id_producto=2, cantidad_solicitada=3, costo_unitario=2000.0)

        orden = OrdenCompra(
            id_orden_compra=oc_id,
            id_relacion=str(uuid.uuid4()),
            id_proveedor=1,
            id_almacen_destino=1,
            id_empleado=1,
            fecha_orden=date(2026, 11, 1),
            fecha_estimada=date(2026, 11, 10),
            detalles=[d1, d2]
        )

        assert orden.total_orden == 8000.0
        assert orden.estado == EstadoOrdenCompra.EMITIDA
        assert orden.rechazo is False

    def test_orden_compra_fecha_estimada_invalida(self):
        with pytest.raises(ValueError, match="no puede ser anterior"):
            OrdenCompra(
                id_orden_compra=str(uuid.uuid4()),
                id_relacion=str(uuid.uuid4()),
                id_proveedor=1,
                id_almacen_destino=1,
                id_empleado=1,
                fecha_orden=date(2026, 11, 15),
                fecha_estimada=date(2026, 11, 10)
            )

    def test_orden_compra_cancelar_rollback(self):
        orden = OrdenCompra(
            id_orden_compra=str(uuid.uuid4()),
            id_relacion=str(uuid.uuid4()),
            id_proveedor=1,
            id_almacen_destino=1,
            id_empleado=1,
            fecha_orden=date(2026, 11, 1),
            fecha_estimada=date(2026, 11, 10)
        )
        orden.cancelar_con_rollback()
        assert orden.estado == EstadoOrdenCompra.CANCELADA
        assert orden.rechazo is True


class TestRecepcionCompraDomain:
    def test_recepcion_compra_valida(self):
        rec_id = str(uuid.uuid4())
        d_rec = DetalleRecepcion(
            id_recepcion=rec_id,
            id_producto=10,
            cantidad_recibida=5
        )
        recepcion = RecepcionCompra(
            id_recepcion=rec_id,
            id_relacion=str(uuid.uuid4()),
            id_orden_compra=str(uuid.uuid4()),
            id_despacho=str(uuid.uuid4()),
            detalles=[d_rec]
        )
        assert recepcion.estado == EstadoRecepcion.ACEPTADA_TOTAL
        assert recepcion.rechazo is False

    def test_recepcion_compra_rechazar(self):
        recepcion = RecepcionCompra(
            id_recepcion=str(uuid.uuid4()),
            id_relacion=str(uuid.uuid4()),
            id_orden_compra=str(uuid.uuid4()),
            id_despacho=str(uuid.uuid4())
        )
        recepcion.rechazar()
        assert recepcion.estado == EstadoRecepcion.RECHAZADA
        assert recepcion.rechazo is True


class TestComprasApplicationService:
    def test_emitir_orden_exitoso(self):
        orden_repo = MagicMock()
        recepcion_repo = MagicMock()
        orden_repo.guardar.side_effect = lambda o: o

        service = ComprasApplicationService(orden_repo, recepcion_repo)
        dto = EmitirOrdenCompraDTO(
            id_relacion=str(uuid.uuid4()),
            id_proveedor=1,
            id_almacen_destino=1,
            id_empleado=2,
            fecha_estimada=(date.today() + timedelta(days=5)).isoformat(),
            items=[
                DetalleOrdenInputDTO(id_producto=1, cantidad_solicitada=10, costo_unitario=500.0)
            ]
        )

        orden = service.emitir_orden(dto)
        assert orden.id_orden_compra is not None
        assert orden.total_orden == 5000.0
        assert orden.estado == EstadoOrdenCompra.EMITIDA
        orden_repo.guardar.assert_called_once()

    def test_registrar_recepcion_actualiza_orden_a_completada(self):
        orden_repo = MagicMock()
        recepcion_repo = MagicMock()

        oc_id = str(uuid.uuid4())
        orden_mock = OrdenCompra(
            id_orden_compra=oc_id,
            id_relacion=str(uuid.uuid4()),
            id_proveedor=1,
            id_almacen_destino=1,
            id_empleado=1,
            fecha_orden=date.today(),
            fecha_estimada=date.today() + timedelta(days=2)
        )
        orden_repo.buscar_por_id.return_value = orden_mock
        recepcion_repo.guardar.side_effect = lambda r: r

        service = ComprasApplicationService(orden_repo, recepcion_repo)
        dto = RegistrarRecepcionDTO(
            id_relacion=str(uuid.uuid4()),
            id_orden_compra=oc_id,
            id_despacho=str(uuid.uuid4()),
            estado="ACEPTADA_TOTAL",
            items=[DetalleRecepcionInputDTO(id_producto=1, cantidad_recibida=10)]
        )

        rec = service.registrar_recepcion(dto)
        assert rec.estado == EstadoRecepcion.ACEPTADA_TOTAL
        assert orden_mock.estado == EstadoOrdenCompra.COMPLETADA
        assert orden_repo.guardar.call_count == 1

    def test_registrar_recepcion_orden_no_encontrada(self):
        orden_repo = MagicMock()
        recepcion_repo = MagicMock()
        orden_repo.buscar_por_id.return_value = None

        service = ComprasApplicationService(orden_repo, recepcion_repo)
        dto = RegistrarRecepcionDTO(
            id_relacion=str(uuid.uuid4()),
            id_orden_compra=str(uuid.uuid4()),
            id_despacho=str(uuid.uuid4()),
            estado="ACEPTADA_TOTAL",
            items=[DetalleRecepcionInputDTO(id_producto=1, cantidad_recibida=10)]
        )

        with pytest.raises(OrdenCompraNoEncontradaException):
            service.registrar_recepcion(dto)

    def test_rollback_compensacion_cancela_orden(self):
        orden_repo = MagicMock()
        recepcion_repo = MagicMock()

        rel_id = str(uuid.uuid4())
        orden_mock = OrdenCompra(
            id_orden_compra=str(uuid.uuid4()),
            id_relacion=rel_id,
            id_proveedor=1,
            id_almacen_destino=1,
            id_empleado=1,
            fecha_orden=date.today(),
            fecha_estimada=date.today() + timedelta(days=2)
        )
        orden_repo.buscar_por_relacion.return_value = orden_mock
        orden_repo.guardar.side_effect = lambda o: o

        service = ComprasApplicationService(orden_repo, recepcion_repo)
        res = service.ejecutar_rollback_compensacion(rel_id)

        assert res is not None
        assert res.estado == EstadoOrdenCompra.CANCELADA
        assert res.rechazo is True
        orden_repo.guardar.assert_called_once()
