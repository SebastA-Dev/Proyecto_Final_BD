"""
Pruebas de Integración para la Persistencia ORM de svc_ventas.
"""
from datetime import date
import uuid
import pytest

from svc_ventas.domain.models.entities import (
    PedidoVenta, DetallePedido, Pago, Devolucion, DetalleDevolucion, MotivoDevolucion,
    EstadoPedido, MedioPago, EstadoPago, EstadoDevolucion, CondicionProducto, TipoMotivo
)
from svc_ventas.infrastructure.persistence.models import MotivoDevolucionModel
from svc_ventas.infrastructure.persistence.repositories import (
    DjangoPedidoVentaRepository, DjangoPagoRepository, DjangoDevolucionRepository
)


@pytest.mark.django_db
class TestPersistenceVentas:
    def test_guardar_y_recuperar_pedido_con_detalles(self):
        repo = DjangoPedidoVentaRepository()
        ped_id = str(uuid.uuid4())
        rel_id = str(uuid.uuid4())

        detalles = [
            DetallePedido(id_pedido=ped_id, id_sede=1, id_producto=101, cantidad=5, precio_unitario=2000.0),
            DetallePedido(id_pedido=ped_id, id_sede=1, id_producto=102, cantidad=2, precio_unitario=5000.0)
        ]
        pedido = PedidoVenta(
            id_pedido=ped_id,
            id_sede=1,
            id_relacion=rel_id,
            id_almacen=1,
            id_cliente=1,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=1,
            total_registrado=20000.0,
            detalles=detalles
        )

        guardado = repo.guardar(pedido)
        assert guardado.id_pedido == ped_id

        # Recuperar por ID
        recuperado = repo.buscar_por_id(ped_id, id_sede=1)
        assert recuperado is not None
        assert recuperado.id_relacion == rel_id
        assert len(recuperado.detalles) == 2
        assert recuperado.total_calculado == 20000.0

        # Recuperar por relación Saga
        por_rel = repo.buscar_por_relacion(rel_id)
        assert por_rel is not None
        assert por_rel.id_pedido == ped_id

    def test_guardar_y_recuperar_pagos_por_pedido(self):
        ped_repo = DjangoPedidoVentaRepository()
        pago_repo = DjangoPagoRepository()

        ped_id = str(uuid.uuid4())
        pedido = PedidoVenta(
            id_pedido=ped_id,
            id_sede=2,
            id_relacion=str(uuid.uuid4()),
            id_almacen=2,
            id_cliente=5,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=1,
            total_registrado=50000.0
        )
        ped_repo.guardar(pedido)

        pago1 = Pago(
            id_pago=str(uuid.uuid4()),
            id_pedido=ped_id,
            id_sede=2,
            valor=25000.0,
            medio_pago=MedioPago.TRANSFERENCIA,
            estado=EstadoPago.CONFIRMADO
        )
        pago2 = Pago(
            id_pago=str(uuid.uuid4()),
            id_pedido=ped_id,
            id_sede=2,
            valor=25000.0,
            medio_pago=MedioPago.TARJETA_DEBITO,
            estado=EstadoPago.CONFIRMADO
        )
        pago_repo.guardar(pago1)
        pago_repo.guardar(pago2)

        pagos = pago_repo.listar_por_pedido(ped_id)
        assert len(pagos) == 2
        total_pagado = sum(p.valor for p in pagos)
        assert total_pagado == 50000.0

    def test_guardar_y_recuperar_devolucion(self):
        ped_repo = DjangoPedidoVentaRepository()
        dev_repo = DjangoDevolucionRepository()

        # Crear motivo
        motivo_m = MotivoDevolucionModel.objects.create(
            codigo_motivo="DEF-001",
            tipo_motivo="DEFECTO_FABRICA",
            descripcion="Falla en ensamble",
            afecta_inventario_disponible=False
        )

        ped_id = str(uuid.uuid4())
        pedido = PedidoVenta(
            id_pedido=ped_id,
            id_sede=1,
            id_relacion=str(uuid.uuid4()),
            id_almacen=1,
            id_cliente=1,
            id_direccion_entrega=str(uuid.uuid4()),
            id_empleado=1,
            total_registrado=10000.0
        )
        ped_repo.guardar(pedido)

        dev_id = str(uuid.uuid4())
        devolucion = Devolucion(
            id_devolucion=dev_id,
            id_relacion=str(uuid.uuid4()),
            id_pedido=ped_id,
            id_sede=1,
            id_motivo=motivo_m.id_motivo,
            estado=EstadoDevolucion.SOLICITADA,
            detalles=[
                DetalleDevolucion(
                    id_devolucion=dev_id,
                    id_producto=101,
                    cantidad=1,
                    condicion_producto=CondicionProducto.DEFECTUOSO
                )
            ]
        )
        dev_repo.guardar(devolucion)

        recuperada = dev_repo.buscar_por_id(dev_id)
        assert recuperada is not None
        assert recuperada.id_pedido == ped_id
        assert len(recuperada.detalles) == 1
        assert recuperada.detalles[0].condicion_producto == CondicionProducto.DEFECTUOSO
