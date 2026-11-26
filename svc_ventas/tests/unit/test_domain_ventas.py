"""
Pruebas Unitarias para el Dominio y Capa de Aplicación de svc_ventas.
"""
from datetime import date
import uuid
import pytest
from unittest.mock import MagicMock

from svc_ventas.domain.models.entities import (
    PedidoVenta, DetallePedido, Pago, Devolucion, DetalleDevolucion,
    EstadoPedido, MedioPago, EstadoPago, EstadoDevolucion, CondicionProducto
)
from svc_ventas.domain.exceptions.exceptions import (
    PedidoNoEncontradoException, PagoInvalidoException, EstadoInvalidoException
)
from svc_ventas.application.services.ventas_services import VentasApplicationService
from svc_ventas.application.dtos.ventas_dtos import (
    CrearPedidoDTO, DetallePedidoInputDTO,
    RegistrarPagoDTO, RegistrarDevolucionDTO, DetalleDevolucionInputDTO
)


class TestDetallePedidoDomain:
    def test_creacion_detalle_valido_y_subtotal(self):
        det = DetallePedido(
            id_pedido=str(uuid.uuid4()),
            id_sede=1,
            id_producto=10,
            cantidad=3,
            precio_unitario=15000.0
        )
        assert det.subtotal == 45000.0

    def test_detalle_con_sede_invalida_lanza_error(self):
        # Sede 5 (CEDI Funza) debe ser válida según DDLFragmentacionHorizontal.sql
        det_cedi = DetallePedido(
            id_pedido=str(uuid.uuid4()),
            id_sede=5,
            id_producto=10,
            cantidad=1,
            precio_unitario=15000.0
        )
        assert det_cedi.id_sede == 5

        with pytest.raises(ValueError, match="id_sede fuera de rango"):
            DetallePedido(
                id_pedido=str(uuid.uuid4()),
                id_sede=6,
                id_producto=10,
                cantidad=3,
                precio_unitario=15000.0
            )

    def test_detalle_con_cantidad_cero_o_negativa_lanza_error(self):
        with pytest.raises(ValueError, match="La cantidad debe ser positiva"):
            DetallePedido(
                id_pedido=str(uuid.uuid4()),
                id_sede=2,
                id_producto=10,
                cantidad=0,
                precio_unitario=15000.0
            )


class TestPedidoVentaDomain:
    def test_pedido_venta_valido_y_total_calculado(self):
        p_id = str(uuid.uuid4())
        d1 = DetallePedido(id_pedido=p_id, id_sede=1, id_producto=1, cantidad=2, precio_unitario=100.0)
        d2 = DetallePedido(id_pedido=p_id, id_sede=1, id_producto=2, cantidad=1, precio_unitario=250.0)

        pedido = PedidoVenta(
            id_pedido=p_id,
            id_sede=1,
            id_relacion=str(uuid.uuid4()),
            id_almacen=1,
            id_cliente=10,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=2,
            total_registrado=450.0,
            detalles=[d1, d2]
        )
        assert pedido.total_calculado == 450.0
        assert pedido.estado == EstadoPedido.PENDIENTE
        assert pedido.rechazo is False

    def test_transiciones_de_estado_pedido(self):
        pedido = PedidoVenta(
            id_pedido=str(uuid.uuid4()),
            id_sede=2,
            id_relacion=str(uuid.uuid4()),
            id_almacen=1,
            id_cliente=10,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=2,
            total_registrado=100.0
        )
        pedido.confirmar()
        assert pedido.estado == EstadoPedido.CONFIRMADO

        despacho_id = str(uuid.uuid4())
        pedido.despachar(despacho_id)
        assert pedido.estado == EstadoPedido.DESPACHADO
        assert pedido.id_despacho == despacho_id

        pedido.entregar()
        assert pedido.estado == EstadoPedido.ENTREGADO

    def test_cancelar_con_rollback_saga(self):
        pedido = PedidoVenta(
            id_pedido=str(uuid.uuid4()),
            id_sede=3,
            id_relacion=str(uuid.uuid4()),
            id_almacen=1,
            id_cliente=10,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=2,
            total_registrado=100.0
        )
        pedido.cancelar_con_rollback()
        assert pedido.estado == EstadoPedido.CANCELADO
        assert pedido.rechazo is True


class TestPagoDomain:
    def test_pago_valido_y_confirmacion(self):
        pago = Pago(
            id_pago=str(uuid.uuid4()),
            id_pedido=str(uuid.uuid4()),
            id_sede=1,
            valor=50000.0,
            medio_pago=MedioPago.TRANSFERENCIA
        )
        assert pago.estado == EstadoPago.PENDIENTE
        pago.confirmar()
        assert pago.estado == EstadoPago.CONFIRMADO
        assert pago.rechazo is False

    def test_pago_rechazar_activa_rollback(self):
        pago = Pago(
            id_pago=str(uuid.uuid4()),
            id_pedido=str(uuid.uuid4()),
            id_sede=1,
            valor=50000.0,
            medio_pago=MedioPago.TARJETA_CREDITO
        )
        pago.rechazar()
        assert pago.estado == EstadoPago.RECHAZADO
        assert pago.rechazo is True


class TestVentasApplicationService:
    def test_crear_pedido_exitoso(self):
        p_repo = MagicMock()
        pago_repo = MagicMock()
        dev_repo = MagicMock()
        p_repo.guardar.side_effect = lambda p: p

        service = VentasApplicationService(p_repo, pago_repo, dev_repo)
        dto = CrearPedidoDTO(
            id_sede=1,
            id_relacion=str(uuid.uuid4()),
            id_almacen=1,
            id_cliente=10,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=1,
            items=[
                DetallePedidoInputDTO(id_producto=101, cantidad=2, precio_unitario=5000.0),
                DetallePedidoInputDTO(id_producto=102, cantidad=1, precio_unitario=10000.0)
            ]
        )

        res = service.crear_pedido(dto)
        assert res.id_pedido is not None
        assert res.total_registrado == 20000.0
        assert res.estado == EstadoPedido.PENDIENTE
        assert len(res.detalles) == 2
        p_repo.guardar.assert_called_once()

    def test_compensacion_rollback_saga(self):
        p_repo = MagicMock()
        pago_repo = MagicMock()
        dev_repo = MagicMock()

        rel_id = str(uuid.uuid4())
        pedido_mock = PedidoVenta(
            id_pedido=str(uuid.uuid4()),
            id_sede=1,
            id_relacion=rel_id,
            id_almacen=1,
            id_cliente=10,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=1,
            total_registrado=15000.0
        )
        p_repo.buscar_por_relacion.return_value = pedido_mock
        p_repo.guardar.side_effect = lambda p: p

        service = VentasApplicationService(p_repo, pago_repo, dev_repo)
        res = service.ejecutar_rollback_compensacion(rel_id)

        assert res is not None
        assert res.estado == EstadoPedido.CANCELADO
        assert res.rechazo is True
        p_repo.guardar.assert_called_once()

    def test_registrar_pago_completo_confirma_pedido(self):
        p_repo = MagicMock()
        pago_repo = MagicMock()
        dev_repo = MagicMock()

        ped_id = str(uuid.uuid4())
        pedido_mock = PedidoVenta(
            id_pedido=ped_id,
            id_sede=1,
            id_relacion=str(uuid.uuid4()),
            id_almacen=1,
            id_cliente=10,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=1,
            total_registrado=10000.0
        )
        p_repo.buscar_por_id.return_value = pedido_mock
        p_repo.guardar.side_effect = lambda p: p

        pago_guardado = Pago(
            id_pago=str(uuid.uuid4()),
            id_pedido=ped_id,
            id_sede=1,
            valor=10000.0,
            medio_pago=MedioPago.TRANSFERENCIA,
            estado=EstadoPago.CONFIRMADO
        )
        pago_repo.guardar.return_value = pago_guardado
        pago_repo.listar_por_pedido.return_value = [pago_guardado]

        service = VentasApplicationService(p_repo, pago_repo, dev_repo)
        dto = RegistrarPagoDTO(
            id_pedido=ped_id,
            id_sede=1,
            valor=10000.0,
            medio_pago="TRANSFERENCIA"
        )
        p = service.registrar_pago(dto)
        assert p.estado == EstadoPago.CONFIRMADO
        assert pedido_mock.estado == EstadoPedido.CONFIRMADO

    def test_crear_pedido_reserva_stock_http_exitosa(self):
        p_repo = MagicMock()
        pago_repo = MagicMock()
        dev_repo = MagicMock()
        p_repo.guardar.side_effect = lambda p: p

        http_client = MagicMock()
        http_client.is_configured.side_effect = lambda var: var in (
            "TERCEROS_SERVICE_URL",
            "INVENTARIOS_SERVICE_URL",
        )
        http_client.get.return_value = (200, {"id_cliente": 10})
        http_client.post.return_value = (200, {"estado_reserva": "CONFIRMADA"})

        service = VentasApplicationService(p_repo, pago_repo, dev_repo, http_client=http_client)
        dto = CrearPedidoDTO(
            id_sede=1,
            id_relacion=str(uuid.uuid4()),
            id_almacen=1,
            id_cliente=10,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=1,
            items=[
                DetallePedidoInputDTO(id_producto=101, cantidad=2, precio_unitario=5000.0),
                DetallePedidoInputDTO(id_producto=102, cantidad=1, precio_unitario=10000.0),
            ],
        )

        res = service.crear_pedido(dto)
        assert res.estado == EstadoPedido.PENDIENTE
        assert res.rechazo is False
        http_client.get.assert_called_once_with("TERCEROS_SERVICE_URL", "/api/v1/clientes/10/")
        assert http_client.post.call_count == 2

    def test_crear_pedido_ejecuta_compensacion_automatica_si_falla_reserva_409(self):
        p_repo = MagicMock()
        pago_repo = MagicMock()
        dev_repo = MagicMock()
        p_repo.guardar.side_effect = lambda p: p

        http_client = MagicMock()
        http_client.is_configured.side_effect = lambda var: var == "INVENTARIOS_SERVICE_URL"
        # Primer ítem reserva OK (200), segundo ítem falla por stock (409) -> debe liberar el primero
        http_client.post.side_effect = [
            (200, {"estado_reserva": "CONFIRMADA"}),
            (409, {"error": "Stock insuficiente", "rechazo": True}),
            (200, {"estado_reserva": "LIBERADA"}),
        ]

        service = VentasApplicationService(p_repo, pago_repo, dev_repo, http_client=http_client)
        rel_id = str(uuid.uuid4())
        dto = CrearPedidoDTO(
            id_sede=2,
            id_relacion=rel_id,
            id_almacen=2,
            id_cliente=10,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=1,
            items=[
                DetallePedidoInputDTO(id_producto=101, cantidad=2, precio_unitario=5000.0),
                DetallePedidoInputDTO(id_producto=102, cantidad=50, precio_unitario=10000.0),
            ],
        )

        res = service.crear_pedido(dto)
        assert res.estado == EstadoPedido.CANCELADO
        assert res.rechazo is True
        assert http_client.post.call_count == 3
        liberar_call = http_client.post.call_args_list[2]
        assert liberar_call.args[1] == "/api/v1/inventarios/liberar/"
        assert liberar_call.args[2]["id_producto"] == 101
        assert liberar_call.args[2]["id_relacion"] == rel_id
