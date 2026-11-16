"""
Pruebas de Integración para la Persistencia y Consulta de Vistas en svc_reportes.
"""
from datetime import date
import uuid
import pytest

from svc_reportes.infrastructure.persistence.models import (
    VwInventariosConsolidadoModel, VwPedidosVentaConsolidadoModel
)
from svc_reportes.infrastructure.persistence.repositories import DjangoReportesRepository


@pytest.mark.django_db
class TestPersistenceReportes:
    def test_obtener_inventarios_consolidados_y_alertas(self):
        repo = DjangoReportesRepository()

        # Crear registros en la vista consolidada
        VwInventariosConsolidadoModel.objects.create(
            id_sede=1,
            id_almacen=1,
            id_producto=101,
            id_ubicacion=1,
            existencia_fisica=100,
            existencia_reservada=20,
            existencia_disponible=80,
            stock_minimo=50
        )
        VwInventariosConsolidadoModel.objects.create(
            id_sede=2,
            id_almacen=2,
            id_producto=102,
            id_ubicacion=2,
            existencia_fisica=20,
            existencia_reservada=10,
            existencia_disponible=10,
            stock_minimo=30  # Alerta: disp (10) < min (30)
        )

        todos = repo.obtener_inventarios_consolidados()
        assert len(todos) == 2

        por_sede = repo.obtener_inventarios_consolidados(id_sede=1)
        assert len(por_sede) == 1
        assert por_sede[0].id_sede == 1

        alertas = repo.obtener_alertas_stock_minimo()
        assert len(alertas) == 1
        assert alertas[0].id_producto == 102

    def test_obtener_pedidos_consolidados(self):
        repo = DjangoReportesRepository()

        VwPedidosVentaConsolidadoModel.objects.create(
            id_pedido=uuid.uuid4(),
            id_sede=1,
            id_relacion=uuid.uuid4(),
            id_almacen=1,
            id_cliente=1,
            id_direccion_entrega=uuid.uuid4(),
            id_empleado=1,
            fecha_pedido=date.today(),
            estado="CONFIRMADO",
            total_registrado=45000.0,
            rechazo=False
        )
        VwPedidosVentaConsolidadoModel.objects.create(
            id_pedido=uuid.uuid4(),
            id_sede=2,
            id_relacion=uuid.uuid4(),
            id_almacen=2,
            id_cliente=2,
            id_direccion_entrega=uuid.uuid4(),
            id_empleado=2,
            fecha_pedido=date.today(),
            estado="CANCELADO",
            total_registrado=15000.0,
            rechazo=True
        )

        pedidos = repo.obtener_pedidos_consolidados()
        assert len(pedidos) == 2

        pedidos_sede_1 = repo.obtener_pedidos_consolidados(id_sede=1)
        assert len(pedidos_sede_1) == 1
        assert pedidos_sede_1[0].id_sede == 1
