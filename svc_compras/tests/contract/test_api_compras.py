"""
Pruebas de Contrato y API REST para svc_compras.
"""
from datetime import date, timedelta
import uuid
import pytest
from rest_framework.test import APIClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt

pytestmark = [pytest.mark.django_db, pytest.mark.urls('svc_compras.config.urls')]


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


def test_emitir_orden_compra_api(client):
    payload = {
        "id_relacion": str(uuid.uuid4()),
        "id_proveedor": 1,
        "id_almacen_destino": 1,
        "id_empleado": 1,
        "fecha_estimada": (date.today() + timedelta(days=5)).isoformat(),
        "items": [
            {
                "id_producto": 101,
                "cantidad_solicitada": 10,
                "costo_unitario": 20000.0
            },
            {
                "id_producto": 102,
                "cantidad_solicitada": 5,
                "costo_unitario": 10000.0
            }
        ]
    }
    response = client.post('/api/v1/ordenes/', payload, format='json')
    assert response.status_code == 201
    data = response.json()
    assert "id_orden_compra" in data
    assert data["total_orden"] == 250000.0
    assert data["estado"] == "EMITIDA"
    assert data["rechazo"] is False


def test_consultar_orden_compra_detalle_api(client):
    # Crear primero
    payload = {
        "id_relacion": str(uuid.uuid4()),
        "id_proveedor": 2,
        "id_almacen_destino": 1,
        "id_empleado": 3,
        "fecha_estimada": (date.today() + timedelta(days=4)).isoformat(),
        "items": [
            {
                "id_producto": 201,
                "cantidad_solicitada": 4,
                "costo_unitario": 5000.0
            }
        ]
    }
    create_res = client.post('/api/v1/ordenes/', payload, format='json')
    assert create_res.status_code == 201
    oc_id = create_res.json()["id_orden_compra"]

    # Consultar
    get_res = client.get(f'/api/v1/ordenes/{oc_id}/')
    assert get_res.status_code == 200
    data = get_res.json()
    assert data["id_orden_compra"] == oc_id
    assert len(data["detalles"]) == 1
    assert data["detalles"][0]["id_producto"] == 201
    assert data["detalles"][0]["subtotal"] == 20000.0


def test_registrar_recepcion_compra_api(client):
    # 1. Emitir Orden
    payload_orden = {
        "id_relacion": str(uuid.uuid4()),
        "id_proveedor": 1,
        "id_almacen_destino": 1,
        "id_empleado": 1,
        "fecha_estimada": (date.today() + timedelta(days=5)).isoformat(),
        "items": [
            {
                "id_producto": 101,
                "cantidad_solicitada": 10,
                "costo_unitario": 20000.0
            }
        ]
    }
    create_orden = client.post('/api/v1/ordenes/', payload_orden, format='json')
    oc_id = create_orden.json()["id_orden_compra"]

    # 2. Registrar Recepción en Rampa
    payload_recepcion = {
        "id_relacion": str(uuid.uuid4()),
        "id_orden_compra": oc_id,
        "id_despacho": str(uuid.uuid4()),
        "estado": "ACEPTADA_TOTAL",
        "items": [
            {
                "id_producto": 101,
                "cantidad_recibida": 10
            }
        ]
    }
    create_rec = client.post('/api/v1/recepciones/', payload_recepcion, format='json')
    assert create_rec.status_code == 201
    rec_data = create_rec.json()
    assert "id_recepcion" in rec_data
    assert rec_data["id_orden_compra"] == oc_id
    assert rec_data["estado"] == "ACEPTADA_TOTAL"
    assert rec_data["rechazo"] is False

    # 3. Verificar que la orden cambió a COMPLETADA
    get_orden = client.get(f'/api/v1/ordenes/{oc_id}/')
    assert get_orden.status_code == 200
    assert get_orden.json()["estado"] == "COMPLETADA"

    # 4. Listar recepciones sin filtro obligatorio
    list_rec = client.get('/api/v1/recepciones/')
    assert list_rec.status_code == 200
    assert len(list_rec.json()) >= 1


def test_registrar_recepcion_orden_no_existente_retorna_404(client):
    payload_recepcion = {
        "id_relacion": str(uuid.uuid4()),
        "id_orden_compra": str(uuid.uuid4()),
        "id_despacho": str(uuid.uuid4()),
        "estado": "ACEPTADA_TOTAL",
        "items": [
            {
                "id_producto": 101,
                "cantidad_recibida": 5
            }
        ]
    }
    response = client.post('/api/v1/recepciones/', payload_recepcion, format='json')
    assert response.status_code == 404
