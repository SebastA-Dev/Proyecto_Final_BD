"""
Pruebas Unitarias para el Dominio y Capa de Aplicación de svc_reportes.
"""
from datetime import date
import uuid
import pytest
from unittest.mock import MagicMock

from svc_reportes.domain.models.entities import (
    ConsolidadoInventario, ConsolidadoPedidoVenta, KpisVentas, KpisInventarios
)
from svc_reportes.application.services.reportes_services import ReportesApplicationService


class TestConsolidadoInventarioDomain:
    def test_alerta_bajo_stock_minimo(self):
        item_normal = ConsolidadoInventario(
            id_sede=1,
            id_almacen=1,
            id_producto=10,
            id_ubicacion=1,
            existencia_fisica=100,
            existencia_reservada=20,
            existencia_disponible=80,
            stock_minimo=50
        )
        assert item_normal.esta_bajo_stock_minimo() is False

        item_critico = ConsolidadoInventario(
            id_sede=1,
            id_almacen=1,
            id_producto=10,
            id_ubicacion=1,
            existencia_fisica=30,
            existencia_reservada=15,
            existencia_disponible=15,
            stock_minimo=20
        )
        assert item_critico.esta_bajo_stock_minimo() is True


class TestKpisCalculationsDomain:
    def test_kpis_ventas_calculo_con_pedidos_y_rechazo_saga(self):
        pedidos = [
            ConsolidadoPedidoVenta(
                id_pedido=str(uuid.uuid4()),
                id_sede=1,
                id_relacion=str(uuid.uuid4()),
                id_almacen=1,
                id_cliente=1,
                id_direccion_entrega=str(uuid.uuid4()),
                id_empleado=1,
                fecha_pedido=date.today(),
                estado="CONFIRMADO",
                total_registrado=100000.0,
                rechazo=False
            ),
            ConsolidadoPedidoVenta(
                id_pedido=str(uuid.uuid4()),
                id_sede=2,
                id_relacion=str(uuid.uuid4()),
                id_almacen=2,
                id_cliente=2,
                id_direccion_entrega=str(uuid.uuid4()),
                id_empleado=1,
                fecha_pedido=date.today(),
                estado="ENTREGADO",
                total_registrado=50000.0,
                rechazo=False
            ),
            ConsolidadoPedidoVenta(
                id_pedido=str(uuid.uuid4()),
                id_sede=1,
                id_relacion=str(uuid.uuid4()),
                id_almacen=1,
                id_cliente=3,
                id_direccion_entrega=str(uuid.uuid4()),
                id_empleado=1,
                fecha_pedido=date.today(),
                estado="CANCELADO",
                total_registrado=30000.0,
                rechazo=True  # Saga rollback
            ),
            ConsolidadoPedidoVenta(
                id_pedido=str(uuid.uuid4()),
                id_sede=3,
                id_relacion=str(uuid.uuid4()),
                id_almacen=3,
                id_cliente=4,
                id_direccion_entrega=str(uuid.uuid4()),
                id_empleado=1,
                fecha_pedido=date.today(),
                estado="CANCELADO",
                total_registrado=20000.0,
                rechazo=True  # Saga rollback
            )
        ]

        kpis = KpisVentas.calcular(pedidos)
        assert kpis.total_pedidos == 4
        assert kpis.pedidos_confirmados == 2
        assert kpis.pedidos_cancelados == 2
        assert kpis.total_ventas_valor == 150000.0
        assert kpis.tasa_rechazo_saga_pct == 50.0
        assert kpis.ventas_por_sede[1] == 100000.0
        assert kpis.ventas_por_sede[2] == 50000.0

    def test_kpis_inventarios_calculo(self):
        items = [
            ConsolidadoInventario(1, 1, 1, 1, 100, 20, 80, 50),
            ConsolidadoInventario(2, 2, 2, 2, 50, 40, 10, 30),  # bajo minimo
            ConsolidadoInventario(3, 3, 3, 3, 200, 0, 200, 100)
        ]
        kpis = KpisInventarios.calcular(items)
        assert kpis.total_existencia_fisica == 350
        assert kpis.total_existencia_reservada == 60
        assert kpis.total_existencia_disponible == 290
        assert kpis.total_items_registrados == 3
        assert kpis.items_bajo_stock_minimo == 1


class TestReportesApplicationService:
    def test_calcular_kpis_ventas_service(self):
        repo = MagicMock()
        repo.obtener_pedidos_consolidados.return_value = [
            ConsolidadoPedidoVenta(
                id_pedido=str(uuid.uuid4()),
                id_sede=1,
                id_relacion=str(uuid.uuid4()),
                id_almacen=1,
                id_cliente=1,
                id_direccion_entrega=str(uuid.uuid4()),
                id_empleado=1,
                fecha_pedido=date.today(),
                estado="CONFIRMADO",
                total_registrado=80000.0,
                rechazo=False
            )
        ]
        service = ReportesApplicationService(repo)
        kpis = service.calcular_kpis_ventas()
        assert kpis.total_pedidos == 1
        assert kpis.total_ventas_valor == 80000.0
        assert kpis.tasa_rechazo_saga_pct == 0.0

    def test_obtener_alertas_stock_service(self):
        repo = MagicMock()
        item_alerta = ConsolidadoInventario(1, 1, 10, 1, 20, 10, 10, 50)
        repo.obtener_alertas_stock_minimo.return_value = [item_alerta]

        service = ReportesApplicationService(repo)
        alertas = service.obtener_alertas_stock_critico()
        assert len(alertas) == 1
        assert alertas[0].id_producto == 10
