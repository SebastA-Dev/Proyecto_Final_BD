"""
Pruebas de Contrato y Endpoints REST para svc_reportes.
"""
from datetime import date
import uuid
import pytest
from rest_framework.test import APIClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt
from shared_kernel.infrastructure.redis_pubsub import (
    InMemoryReportesEventBus,
    publish_reportes_change,
    set_reportes_event_bus,
)

from svc_reportes.infrastructure.messaging.subscriber import (
    ReportesPubSubSubscriber,
    clear_local_refresh_history,
)

from svc_reportes.infrastructure.persistence.models import (
    VwInventariosConsolidadoModel, VwPedidosVentaConsolidadoModel
)

pytestmark = [pytest.mark.django_db, pytest.mark.urls('svc_reportes.config.urls')]


@pytest.fixture
def client():
    c = APIClient()
    token = generate_jwt({
        "user_id": 1,
        "username": "admin_test",
        "rol": "ADMINISTRADOR",
        "sede_id": 1,
        "tenant_id": "tenant-test",
    })
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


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

    # 4. Alertas filtradas por id_sede
    res_alert_sede_1 = client.get('/api/v1/inventarios/alertas/?id_sede=1')
    assert res_alert_sede_1.status_code == 200
    assert res_alert_sede_1.json() == []

    res_alert_sede_2 = client.get('/api/v1/inventarios/alertas/?id_sede=2')
    assert res_alert_sede_2.status_code == 200
    data_sede_2 = res_alert_sede_2.json()
    assert len(data_sede_2) == 1
    assert data_sede_2[0]["id_sede"] == 2
    assert data_sede_2[0]["id_producto"] == 202


def test_rbac_reportes_estricto_doc_tex():
    anon = APIClient()
    assert anon.get('/api/v1/ventas/kpis/').status_code == 401

    gerencia = APIClient()
    gerencia.credentials(
        HTTP_AUTHORIZATION="Bearer "
        + generate_jwt({"user_id": 6, "username": "ger_ricardo", "rol": "GERENCIA", "sede_id": 2})
    )
    assert gerencia.get('/api/v1/ventas/kpis/').status_code == 200
    assert gerencia.get('/api/v1/inventarios/kpis/').status_code == 200

    auditor = APIClient()
    auditor.credentials(
        HTTP_AUTHORIZATION="Bearer "
        + generate_jwt({"user_id": 18, "username": "audit_diana", "rol": "AUDITOR", "sede_id": 5})
    )
    assert auditor.get('/api/v1/ventas/kpis/').status_code == 403
    assert auditor.get('/api/v1/inventarios/kpis/').status_code == 403


def test_administrativos_pubsub_y_refresco_endpoints(client):
    clear_local_refresh_history()
    bus = InMemoryReportesEventBus()
    set_reportes_event_bus(bus)
    subscriber = ReportesPubSubSubscriber()
    subscriber.bind_in_memory_bus()

    try:
        # Un servicio operativo publica un cambio hacia el suscriptor único (reportes)
        publish_reportes_change(
            servicio="svc_ventas",
            entidad="pedidos",
            operacion="INSERT",
            recurso="/api/v1/pedidos/",
            id_sede=1,
        )

        res_resumen = client.get('/api/v1/administrativos/resumen/')
        assert res_resumen.status_code == 200
        body = res_resumen.json()
        assert "ventas" in body
        assert "inventarios" in body
        assert body["pubsub_status"]["canal"] == "reportes:cambios"
        assert body["pubsub_status"]["suscriptor"] == "svc_reportes"
        assert body["pubsub_status"]["eventos_recientes"] >= 1

        res_eventos = client.get('/api/v1/administrativos/eventos-refresco/')
        assert res_eventos.status_code == 200
        eventos = res_eventos.json()["eventos"]
        assert any(e["esquema_origen"] == "ventas" and e["tabla_origen"] == "pedidos" for e in eventos)

        # Refresco manual permitido para ADMINISTRADOR y denegado para GERENCIA (solo lectura)
        assert client.post('/api/v1/administrativos/refrescar/', {}, format='json').status_code == 200

        gerencia = APIClient()
        gerencia.credentials(
            HTTP_AUTHORIZATION="Bearer "
            + generate_jwt({"user_id": 6, "username": "ger_ricardo", "rol": "GERENCIA", "sede_id": 2})
        )
        assert gerencia.post('/api/v1/administrativos/refrescar/', {}, format='json').status_code == 403
    finally:
        set_reportes_event_bus(None)
        clear_local_refresh_history()


def test_consultas_avanzadas_catalogo_y_ejecucion(client):
    VwInventariosConsolidadoModel.objects.create(
        id_sede=1,
        id_almacen=1,
        id_producto=101,
        id_ubicacion=1,
        existencia_fisica=5,
        existencia_reservada=1,
        existencia_disponible=4,
        stock_minimo=10,
    )

    cat_res = client.get('/api/v1/administrativos/consultas-avanzadas/')
    assert cat_res.status_code == 200
    catalogo = cat_res.json()
    assert len(catalogo) == 20

    for num in (1, 2, 18, 20):
        exec_res = client.get(f'/api/v1/administrativos/consultas-avanzadas/ejecutar/?numero={num}&id_sede=1')
        assert exec_res.status_code == 200
        body = exec_res.json()
        assert body["numero"] == num
        assert isinstance(body["columnas"], list) and len(body["columnas"]) > 0
        assert isinstance(body["filas"], list)
