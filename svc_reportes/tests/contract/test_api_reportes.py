"""
Pruebas de Contrato y Endpoints REST para svc_reportes.
"""
from datetime import date
import uuid
import pytest
from rest_framework.test import APIClient

from svc_reportes.infrastructure.persistence.models import (
    VwInventariosConsolidadoModel, VwPedidosVentaConsolidadoModel
)

pytestmark = [pytest.mark.django_db, pytest.mark.urls('svc_reportes.config.urls')]


@pytest.fixture
def client():
    return APIClient()


def test_kpis_ventas_endpoint(client):
    VwPedidosVentaConsolidadoModel.objects.create(
        id_pedido=uuid.uuid4(),
        id_sede=1,
        id_relacion=uuid.uuid4(),
        id_almacen=1,
        id_cliente=10,
        id_direccion_entrega=uuid.uuid4(),
        id_empleado=1,
        fecha_pedido=date.today(),
        estado="CONFIRMADO",
        total_registrado=120000.0,
        rechazo=False
    )
    VwPedidosVentaConsolidadoModel.objects.create(
        id_pedido=uuid.uuid4(),
        id_sede=2,
        id_relacion=uuid.uuid4(),
        id_almacen=2,
        id_cliente=20,
        id_direccion_entrega=uuid.uuid4(),
        id_empleado=2,
        fecha_pedido=date.today(),
        estado="CANCELADO",
        total_registrado=30000.0,
        rechazo=True
    )

    response = client.get('/api/v1/ventas/kpis/')
    assert response.status_code == 200
    data = response.json()
    assert data["total_pedidos"] == 2
    assert data["pedidos_confirmados"] == 1
    assert data["pedidos_cancelados"] == 1
    assert data["total_ventas_valor"] == 120000.0
    assert data["tasa_rechazo_saga_pct"] == 50.0


def test_pedidos_consolidados_endpoint(client):
    ped_id = uuid.uuid4()
    VwPedidosVentaConsolidadoModel.objects.create(
        id_pedido=ped_id,
        id_sede=3,
        id_relacion=uuid.uuid4(),
        id_almacen=1,
        id_cliente=5,
        id_direccion_entrega=uuid.uuid4(),
        id_empleado=1,
        fecha_pedido=date.today(),
        estado="ENTREGADO",
        total_registrado=75000.0,
        rechazo=False
    )

    response = client.get('/api/v1/ventas/pedidos/?id_sede=3')
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id_pedido"] == str(ped_id)
    assert data[0]["estado"] == "ENTREGADO"


def test_kpis_inventarios_y_alertas_endpoints(client):
    # Crear stock normal y stock crítico
    VwInventariosConsolidadoModel.objects.create(
        id_sede=1,
        id_almacen=1,
        id_producto=201,
        id_ubicacion=1,
        existencia_fisica=100,
        existencia_reservada=10,
        existencia_disponible=90,
        stock_minimo=30
    )
    VwInventariosConsolidadoModel.objects.create(
        id_sede=2,
        id_almacen=1,
        id_producto=202,
        id_ubicacion=2,
        existencia_fisica=15,
        existencia_reservada=5,
        existencia_disponible=10,
        stock_minimo=40  # deficit de 30
    )

    # 1. KPIs
    res_kpis = client.get('/api/v1/inventarios/kpis/')
    assert res_kpis.status_code == 200
    data_kpis = res_kpis.json()
    assert data_kpis["total_existencia_fisica"] == 115
    assert data_kpis["total_existencia_reservada"] == 15
    assert data_kpis["total_existencia_disponible"] == 100
    assert data_kpis["items_bajo_stock_minimo"] == 1

    # 2. Consolidado
    res_cons = client.get('/api/v1/inventarios/consolidado/')
    assert res_cons.status_code == 200
    assert len(res_cons.json()) == 2

    # 3. Alertas
    res_alert = client.get('/api/v1/inventarios/alertas/')
    assert res_alert.status_code == 200
    data_alert = res_alert.json()
    assert len(data_alert) == 1
    assert data_alert[0]["id_producto"] == 202
    assert data_alert[0]["deficit"] == 30
